# Ask the local language model to fill in the form for one report
import os
from typing import Literal

import httpx
from pydantic import BaseModel, ValidationError

from city_reports.categories import MERGED_CATEGORIES
from city_reports.similar_reports import add_similar_reports

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")

# Ollama only lets the model write JSON that fits this schema
# So the model cannot invent a new category
ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "place": {"type": ["string", "null"]},
        "danger": {"type": "string", "enum": ["yes", "no", "not clear"]},
        "category": {"type": "string", "enum": list(MERGED_CATEGORIES)},
    },
    "required": ["place", "danger", "category"],
}
OPTIONS = {
    "temperature": 0,  # always take the most likely word, so a run can be repeated
    "seed": 1,
    "num_ctx": 4096,  # enough for the instructions and the longest report
    "num_predict": 200,  # stops an answer that never ends
}


class Form(BaseModel):
    place: str | None
    danger: Literal["yes", "no", "not clear"] | None
    category: str | None
    # Reasons why a person must look at this form more carefully
    problems: list[str] = []


def simplify(text: str) -> str:
    return " ".join(text.lower().split())


# Check the answer again, because the schema cannot check everything
def read_answer(answer: str, report_text: str) -> Form:
    try:
        form = Form.model_validate_json(answer)
        if form.category not in MERGED_CATEGORIES:
            raise ValueError("unknown category")
    except (ValidationError, ValueError):
        # Do not guess. Empty fields go to a person
        return Form(place=None, danger=None, category=None, problems=["invalid answer"])

    form.problems = []
    if form.place is not None:
        form.place = form.place.strip() or None
    # The model must copy the place. A place that is not in the text is removed
    if form.place and simplify(form.place) not in simplify(report_text):
        form.place = None
        form.problems.append("place not in text")
    return form


def ask_model(client: httpx.Client, instructions: str, question: str) -> str:
    response = client.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": MODEL,
            "stream": False,
            "format": ANSWER_SCHEMA,
            "options": OPTIONS,
            # The instructions are always the same and come first, so Ollama can reuse them
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": question},
            ],
        },
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


# "similar" are earlier reports that help with the category
def fill_form(client: httpx.Client, instructions: str, report_text: str, similar: list[dict] | None = None) -> Form:
    question = add_similar_reports(report_text, similar) if similar else f"Meldung: {report_text}"
    return read_answer(ask_model(client, instructions, question), report_text)
