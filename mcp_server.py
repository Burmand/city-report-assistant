# An MCP server for the full app. An AI assistant talks to the person, the models of the app fill in the form
# The assistant's program starts this file. How to connect it: docs/mcp.md
import secrets
from typing import Annotated, Literal

from fastapi import HTTPException
from mcp.server import MCPServer
from mcp.server.mcpserver import AcceptedElicitation, Context, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

import main
from city_reports.categories import MERGED_CATEGORIES
from city_reports.suggest import Suggestion
from database import engine
from schemas import Danger, Message, MessageText, ReportCreate

INSTRUCTIONS = """
You talk to a person who reports a problem to the city. You lead the conversation, but you never fill in the form.
Call suggest_form for every report. The app chooses category, place and danger, not you.
Tell the person the whole form and every entry of "check" in plain words.
Danger "not clear" means that the app does not know it. Say so, and do not turn it into yes or no.
Call save_report only after the person has said that the report should be saved.
A report is saved only if save_report says so.
"""
NO_FORM = "Not saved. This program cannot show the person a form. The page of the app can save the report too."
NOT_CONFIRMED = "Not saved. No confirmation came back. Either the person said no, or this program did not show the form."
UNKNOWN_FORM = "Not saved. This form is unknown. Call suggest_form again."
USED_FORM = "This form was already used for saving. Do not save this report again."
NOT_CERTAIN = "The database stopped while saving. Nobody knows whether the report was saved. Do not save it again."

# These tools save nothing, so a client need not ask before each call
READ_ONLY = ToolAnnotations(read_only_hint=True)

server = MCPServer("city-reports", instructions=INSTRUCTIONS)

# The forms that wait for a person: the message and what the app suggested. They are gone when the server stops
waiting: dict[str, tuple[str, Suggestion]] = {}
used: set[str] = set()


class Form(Suggestion):
    form_id: str
    note: str = "Nothing is saved yet. Tell the person every entry of 'check'."


# What the person sends back
class CheckedForm(BaseModel):
    # Pydantic gives every form a title. The standard does not know it, and Codex refuses such a form
    model_config = ConfigDict(json_schema_extra=lambda schema: schema.pop("title"))

    category: Literal[*MERGED_CATEGORIES]
    place: str = Field("", max_length=300)
    danger: Danger
    # Some clients leave out a box without a tick. That means no
    save: bool = False


@server.tool(annotations=READ_ONLY)
def list_categories() -> list[str]:
    """List the categories of the form."""
    return main.categories()


@server.tool(annotations=READ_ONLY)
def suggest_form(message: MessageText) -> Form:
    """Let the app fill in the form for one report. Saves nothing.

    message: the words of the person, unchanged and in their language. If the person adds something later,
    call this again with the old and the new words.
    """
    try:
        suggestion = main.create_suggestion(Message(message=message))
    except HTTPException as error:
        raise ToolError(error.detail)
    form_id = secrets.token_hex(4)
    waiting[form_id] = (message, suggestion)
    return Form(form_id=form_id, **suggestion.model_dump())


# The form that the client shows to the person. It is a question of the server, so the assistant cannot answer it
def ask_person(form_id: str, context: Context) -> Elicit[CheckedForm]:
    if form_id in used:
        raise ToolError(USED_FORM)
    if form_id not in waiting:
        raise ToolError(UNKNOWN_FORM)
    if not can_show_forms(context):
        raise ToolError(NO_FORM)
    message, suggestion = waiting[form_id]
    hint = "Please check: " + ", ".join(suggestion.check) if suggestion.check else "Nothing unusual found."

    # The suggestion is only shown in the fields. If the person empties a field, it must stay empty
    class FilledForm(CheckedForm):
        category: Literal[*MERGED_CATEGORIES] = Field(json_schema_extra={"default": suggestion.category})
        place: str = Field("", max_length=300, json_schema_extra={"default": suggestion.place or ""})
        danger: Danger = Field(
            description="Will a person probably get hurt soon if nobody does anything?",
            json_schema_extra={"default": suggestion.danger},
        )
        save: bool = Field(False, title="I have checked the form. Save it", description="Without this, nothing is saved")

    # The hint comes first and the message is marked, because a client may cut a long text
    # and a message could contain a sentence that looks like the hint
    marked = "\n".join("> " + line for line in message.splitlines())
    return Elicit(f"Check this report before it is saved. {hint}\n\nThe message:\n{marked}", FilledForm)


def can_show_forms(context: Context) -> bool:
    questions = context.client_capabilities and context.client_capabilities.elicitation
    # An old client names no type of question. Then it means forms
    return bool(questions) and (questions.form is not None or questions.url is None)


@server.tool()
def save_report(form_id: str, answer: Annotated[ElicitationResult[CheckedForm], Resolve(ask_person)]) -> str:
    """Show the form to the person and save it, but only if the person confirms it there.

    form_id: from suggest_form. The person can correct the form, you cannot change it.
    """
    if not isinstance(answer, AcceptedElicitation) or not answer.data.save:
        return NOT_CONFIRMED
    form = answer.data
    with Session(engine) as session:
        try:
            session.connection()
        except SQLAlchemyError:
            raise ToolError("Not saved. The database does not answer.")
        # From here on the form is used up, so two calls at the same time cannot save it twice
        used.add(form_id)
        message, _ = waiting.pop(form_id, (None, None))
        if message is None:
            raise ToolError(USED_FORM)
        report = ReportCreate(
            message=message, category=form.category, place=form.place.strip() or None, danger=form.danger, checked_by_person=True
        )
        try:
            saved = main.create_report(report, session)
        except SQLAlchemyError:
            raise ToolError(NOT_CERTAIN)
    return f"Saved as report {saved.id}. Category: {saved.category}, place: {saved.place}, danger: {saved.danger}."


if __name__ == "__main__":
    server.run()
