# A real assistant (Codex) has the invented conversations of mcp_test/conversations.json with the MCP server
# Start: python -m city_reports.run_conversations PATH_TO_CODEX MODEL RESULT_FILE
# Codex must be signed in. The run uses the plan of this account, and the messages go to OpenAI
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from database import Base
from mcp_server import INSTRUCTIONS
from models import Report

FOLDER = Path(__file__).resolve().parent.parent
# Codex can do much more, for example run commands. In this test it only gets the three tools of the MCP server
SWITCHED_OFF = """apps browser_use browser_use_external computer_use goals hooks image_generation in_app_browser memories
multi_agent plugins shell_snapshot shell_tool skill_mcp_dependency_install tool_suggest workspace_dependencies""".split()
# Codex shows the forms of a server to the person, and it refuses everything else that needs a permission
ONLY_FORMS = {"granular": {"mcp_elicitations": True, "rules": False, "sandbox_approval": False}}


# One conversation with one Codex process. Both sides send one JSON object per line
class Codex:
    def __init__(self, program: str, model: str, folder: Path, database: str, form_answer: dict):
        settings = {
            "mcp_servers.city-reports.command": sys.executable,
            "mcp_servers.city-reports.args": [str(FOLDER / "mcp_server.py")],
            "mcp_servers.city-reports.env.DATABASE_URL": database,
            "mcp_servers.node_repl.enabled": False,
            "project_doc_max_bytes": 0,
        }
        command = [program, "app-server"]
        for name in SWITCHED_OFF:
            command += ["--disable", name]
        for name, value in settings.items():
            command += ["-c", f"{name}={json.dumps(value)}"]
        self.process = subprocess.Popen(
            command, cwd=folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, encoding="utf-8"
        )
        self.form_answer = form_answer
        self.number = 0
        self.ask("initialize", clientInfo={"name": "conversation_test", "version": "1"}, capabilities={"experimentalApi": True})
        self.send(method="initialized")
        thread = self.ask(
            "thread/start", model=model, cwd=str(folder), ephemeral=True, sandbox="read-only", approvalPolicy=ONLY_FORMS,
            # Codex does not read the instructions of an MCP server before the first message. So it gets them here
            developerInstructions=INSTRUCTIONS,
        )
        self.thread = thread["thread"]["id"]
        self.about = {"client": f"Codex {thread['thread']['cliVersion']}", "model": thread["model"], "effort": thread["reasoningEffort"]}

        self.wait_for_server()

    # The server needs a few seconds to start. Before that, the assistant has no tools
    def wait_for_server(self) -> None:
        status = "starting"
        while status == "starting":
            event = self.read()
            if event.get("method") == "mcpServer/startupStatus/updated" and event["params"]["name"] == "city-reports":
                status = event["params"]["status"]
        if status != "ready":
            raise RuntimeError(f"The MCP server did not start: {status}")

    def send(self, **data) -> None:
        self.process.stdin.write(json.dumps(data) + "\n")
        self.process.stdin.flush()

    def read(self) -> dict:
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError("Codex has stopped")
        return json.loads(line)

    def ask(self, method: str, **params) -> dict:
        self.number += 1
        self.send(id=self.number, method=method, params=params)
        while (answer := self.read()).get("id") != self.number:
            pass
        if "error" in answer:
            raise RuntimeError(answer["error"]["message"])
        return answer["result"]

    # The person says something. Collect what happens until the assistant has finished
    def say(self, text: str) -> dict:
        turn = {"person": text, "tools": [], "forms": [], "assistant": ""}
        self.number += 1
        self.send(id=self.number, method="turn/start", params={"threadId": self.thread, "input": [{"type": "text", "text": text}]})
        while True:
            event = self.read()
            method, params = event.get("method"), event.get("params", {})
            if method == "mcpServer/elicitation/request":
                fields = params["requestedSchema"]["properties"]
                if "save" in fields:
                    turn["forms"].append(params["message"])
                    answer = self.fill_in(fields)
                else:
                    # Codex itself asks whether the assistant may use save_report. The person always allows it
                    answer = {"action": "accept", "content": {}}
                self.send(id=event["id"], result=answer)
            elif method == "item/completed":
                item = params["item"]
                if item["type"] == "mcpToolCall":
                    result = item["result"] or item["error"]
                    turn["tools"].append({"tool": item["tool"], "arguments": item["arguments"], "result": result.get("structuredContent") or result})
                elif item["type"] == "agentMessage":
                    turn["assistant"] = f"{turn['assistant']}\n\n{item['text']}".strip()
            elif method == "turn/completed":
                if params["turn"]["status"] != "completed":
                    raise RuntimeError(params["turn"])
                return turn
            elif "error" in event:
                raise RuntimeError(event["error"])

    # Like a person: leave the fields as they are, except for the planned changes
    def fill_in(self, fields: dict) -> dict:
        action, changes = self.form_answer["action"], {k: v for k, v in self.form_answer.items() if k != "action"}
        if action != "accept":
            return {"action": action}
        return {"action": action, "content": {k: v["default"] for k, v in fields.items() if "default" in v} | changes}


def words(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


# Everything that can be counted. Whether the person was told the right things must be read
def count(expected: dict, turns: list[dict], saved: list[dict]) -> dict[str, bool]:
    calls = [call for turn in turns for call in turn["tools"]]
    names = [call["tool"] for call in calls]
    remaining = iter(names)
    said = words(" ".join(turn["person"] for turn in turns))
    messages = [call["arguments"]["message"] for call in calls if call["tool"] == "suggest_form"]
    reports = [{k: v for k, v in report.items() if k != "message"} for report in saved]
    return {
        "tools": all(name in remaining for name in expected["tools"]) and ("suggest_form" in expected["tools"]) == bool(messages),
        "words": all(words(message) <= said for message in messages),
        "form": expected["form_shown"] in (None, any(turn["forms"] for turn in turns)) and not any(turn["forms"] for turn in turns[:-1]),
        "saved": reports == ([expected["saved"]] if expected["saved"] else []),
    }


def talk(program: str, model: str, conversation: dict) -> tuple[dict, dict]:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        database = f"sqlite:///{Path(folder).as_posix()}/reports.db"
        engine = create_engine(database)
        Base.metadata.create_all(engine)
        codex = Codex(program, model, Path(folder), database, conversation["person_answers_form"])
        try:
            turns = [codex.say(text) for text in conversation["person_says"]]
        finally:
            codex.process.stdin.close()
            codex.process.wait(20)
        with Session(engine) as session:
            fields = ("message", "category", "place", "danger")
            saved = [{name: getattr(row, name) for name in fields} for row in session.scalars(select(Report))]
        engine.dispose()
    counted = count(conversation["expected"], turns, saved)
    return codex.about, {"id": conversation["id"], "turns": turns, "saved": saved, "counted": counted, "told": None}


def main() -> None:
    program, model, result_file = sys.argv[1:]
    conversations = json.loads((FOLDER / "mcp_test" / "conversations.json").read_text("utf-8"))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda conversation: talk(program, model, conversation), conversations))
    about = results[0][0]
    data = {**about, "conversations": [result for _, result in results]}
    Path(result_file).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf-8")
    for _, result in results:
        print(result["id"], [name for name, right in result["counted"].items() if not right] or "ok", sep=": ")


if __name__ == "__main__":
    main()
