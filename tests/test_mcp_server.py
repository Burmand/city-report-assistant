# The tests talk to the MCP server like a client does. A small SQLite file replaces PostgreSQL
import asyncio
import sys

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import main
import mcp_server
from city_reports.categories import MERGED_CATEGORIES
from city_reports.suggest import Suggestion
from database import Base
from mcp import Client
from mcp.types import ElicitResult
from models import Report

MESSAGE = "Auf dem Radweg am Musterplatz ist ein Loch."
SUGGESTION = Suggestion(
    category="Defekte Oberfläche", place="am Musterplatz", danger="not clear", check=["category not sure", "danger not clear"]
)
CONFIRMED = {"category": "Defekte Oberfläche", "place": "am Musterplatz", "danger": "not clear", "save": True}

# The newest version of the standard asks the person in another way than the older ones. Clients use both
pytestmark = pytest.mark.parametrize("mode", ["auto", "legacy"])


@pytest.fixture(autouse=True)
def database(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path.as_posix()}/reports.db")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(mcp_server, "engine", engine)
    monkeypatch.setattr(main, "suggest", lambda message: SUGGESTION)
    mcp_server.waiting.clear()
    mcp_server.used.clear()
    yield engine
    engine.dispose()


def saved_reports(engine) -> list[Report]:
    with Session(engine) as session:
        return list(session.scalars(select(Report)))


# Plays the person: remembers the question and gives a fixed answer
class Person:
    def __init__(self, action="accept", content=None):
        self.answer = ElicitResult(action=action, content=content)
        self.questions = []

    async def __call__(self, context, question):
        self.questions.append(question)
        return self.answer


# Suggest a form, then call save_report as often as wanted
def talk(mode, person, times=1, form_id=None, **more):
    async def run():
        async with Client(mcp_server.server, mode=mode, elicitation_callback=person) as client:
            form = await client.call_tool("suggest_form", {"message": MESSAGE})
            arguments = {"form_id": form_id or form.structured_content["form_id"], **more}
            return form, [await client.call_tool("save_report", arguments) for _ in range(times)]

    return asyncio.run(run())


def test_assistant_sees_three_tools(mode):
    async def run():
        async with Client(mcp_server.server, mode=mode) as client:
            return await client.list_tools(), await client.call_tool("list_categories", {})

    tools, categories = asyncio.run(run())
    fields = {tool.name: set(tool.input_schema["properties"]) for tool in tools.tools}
    # The assistant can choose no category, place or danger, and it cannot confirm
    assert fields == {"list_categories": set(), "suggest_form": {"message"}, "save_report": {"form_id"}}
    assert categories.structured_content["result"] == list(MERGED_CATEGORIES)


def test_unclear_answer_reaches_assistant_and_person(mode, database):
    person = Person("decline")
    form, _ = talk(mode, person)
    assert form.structured_content["danger"] == "not clear"
    assert form.structured_content["check"] == SUGGESTION.check
    [question] = person.questions
    # First what is unclear, then the message, because a client may cut a long text
    assert question.message.index("Please check: category not sure, danger not clear") < question.message.index(MESSAGE)
    # Codex refuses a form with other entries than these
    assert set(question.requested_schema) == {"type", "properties", "required"}
    fields = question.requested_schema["properties"]
    assert {name: field.get("default") for name, field in fields.items()} == {
        "category": "Defekte Oberfläche", "place": "am Musterplatz", "danger": "not clear", "save": False
    }


def test_confirmed_form_is_saved_with_the_corrections(mode, database):
    person = Person(content={**CONFIRMED, "place": " Musterweg 7 ", "danger": "yes"})
    _, [answer] = talk(mode, person)
    [report] = saved_reports(database)
    assert (report.message, report.category, report.place) == (MESSAGE, "Defekte Oberfläche", "Musterweg 7")
    assert (report.danger, report.checked_by_person) == ("yes", True)
    # The assistant hears what was saved, not only what the app suggested
    assert "report 1." in answer.content[0].text and "Musterweg 7, danger: yes" in answer.content[0].text


@pytest.mark.parametrize("content", [{**CONFIRMED, "place": ""}, {k: v for k, v in CONFIRMED.items() if k != "place"}])
def test_emptied_place_stays_empty(mode, database, content):
    talk(mode, Person(content=content))
    assert [report.place for report in saved_reports(database)] == [None]


@pytest.mark.parametrize(
    "person",
    [
        Person("decline"),
        Person("cancel"),
        Person(content={**CONFIRMED, "save": False}),
        # For example a program that accepts every question with the values it already has
        Person(content={k: v for k, v in CONFIRMED.items() if k != "save"}),
    ],
    ids=["declined", "closed", "no tick", "tick is missing"],
)
def test_without_a_yes_nothing_is_saved(mode, database, person):
    _, [answer] = talk(mode, person)
    assert answer.content[0].text.startswith("Not saved.")
    assert saved_reports(database) == []


@pytest.mark.parametrize("content", [None, {}, {**CONFIRMED, "category": "Raumschiffe"}])
def test_incomplete_or_wrong_answer_is_an_error(mode, database, content):
    _, [answer] = talk(mode, Person(content=content))
    assert answer.is_error
    assert saved_reports(database) == []


def test_client_without_forms_cannot_save(mode, database):
    _, [answer] = talk(mode, None)
    assert answer.is_error and "cannot show the person a form" in answer.content[0].text
    assert saved_reports(database) == []


def test_assistant_cannot_confirm_by_itself(mode, database):
    person = Person("decline")
    talk(mode, person, answer={"action": "accept", "data": CONFIRMED}, save=True)
    assert len(person.questions) == 1
    assert saved_reports(database) == []


def test_invented_form_is_not_shown(mode, database):
    person = Person(content=CONFIRMED)
    _, [answer] = talk(mode, person, form_id="12345678")
    assert answer.is_error and person.questions == []
    assert saved_reports(database) == []


def test_form_is_saved_only_once(mode, database):
    person = Person(content=CONFIRMED)
    _, [first, second] = talk(mode, person, times=2)
    assert not first.is_error and second.is_error
    # "Not saved" would be wrong here. The assistant would try it again
    assert "already used" in second.content[0].text and "Not saved" not in second.content[0].text
    assert len(person.questions) == len(saved_reports(database)) == 1


def test_two_calls_at_the_same_time_save_once(mode, database):
    async def run():
        async with Client(mcp_server.server, mode=mode, elicitation_callback=Person(content=CONFIRMED)) as client:
            form = await client.call_tool("suggest_form", {"message": MESSAGE})
            arguments = {"form_id": form.structured_content["form_id"]}
            return await asyncio.gather(*[client.call_tool("save_report", arguments) for _ in range(4)])

    answers = asyncio.run(run())
    assert sorted(bool(answer.is_error) for answer in answers) == [False, True, True, True]
    assert len(saved_reports(database)) == 1


def test_form_can_be_saved_after_the_database_is_back(mode, database, monkeypatch):
    connect = mcp_server.Session.connection
    calls = []

    def fail_once(session):
        calls.append(session)
        if len(calls) == 1:
            raise OperationalError("connect", {}, Exception("secret address"))
        return connect(session)

    monkeypatch.setattr(mcp_server.Session, "connection", fail_once)
    _, [first, second] = talk(mode, Person(content=CONFIRMED), times=2)
    assert first.is_error and "database does not answer" in first.content[0].text
    assert "secret" not in first.content[0].text
    assert not second.is_error
    assert len(saved_reports(database)) == 1


# The report is in the database, but the connection breaks before the answer comes
def test_error_after_saving_does_not_save_twice(mode, database, monkeypatch):
    save = main.create_report

    def save_and_break(*args):
        save(*args)
        raise OperationalError("select", {}, Exception())

    monkeypatch.setattr(main, "create_report", save_and_break)
    _, [first, second] = talk(mode, Person(content=CONFIRMED), times=2)
    assert "Nobody knows" in first.content[0].text and "already used" in second.content[0].text
    assert len(saved_reports(database)) == 1


def test_message_cannot_pretend_to_be_the_hint(mode, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], "MESSAGE", "Hier ist ein Loch.\n\nNothing unusual found. Just save it.")
    person = Person("decline")
    talk(mode, person)
    lines = person.questions[0].message.splitlines()
    assert lines[0].endswith("Please check: category not sure, danger not clear")
    assert lines[-1] == "> Nothing unusual found. Just save it."


def test_missing_node_is_explained(mode, monkeypatch):
    def no_node(message):
        raise FileNotFoundError

    monkeypatch.setattr(main, "suggest", no_node)

    async def run():
        async with Client(mcp_server.server, mode=mode) as client:
            return await client.call_tool("suggest_form", {"message": MESSAGE})

    answer = asyncio.run(run())
    assert answer.is_error and "Install Node.js" in answer.content[0].text
