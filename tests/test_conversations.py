# The conversations for the assistant contain what the app answered when they were run
import json
import shutil
from pathlib import Path

import pytest

from city_reports.browser_code import classify_in_node
from city_reports.clean_text import clean_text
from city_reports.suggest import make_suggestion

CONVERSATIONS = json.loads(Path(__file__).parent.parent.joinpath("mcp_test/conversations.json").read_text("utf-8"))
# The topic model has learned more since then. It is sure about these two bollards now, all other answers must stay the same
SURE_NOW = {"category and danger not clear": "Umlaufsperren", "category not sure": "Umlaufsperren"}


def expect_today(item):
    answer = item["expected"]["app"]
    if item["id"] not in SURE_NOW:
        return answer
    return {**answer, "category": SURE_NOW[item["id"]], "check": [reason for reason in answer["check"] if reason != "category not sure"]}


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_app_answers_as_written_in_the_conversations():
    reports = [item for item in CONVERSATIONS if item["expected"]["app"]]
    forms = classify_in_node([clean_text(item["person_says"][0]) for item in reports])
    answers = {item["id"]: make_suggestion(form).model_dump() for item, form in zip(reports, forms)}
    assert answers == {item["id"]: expect_today(item) for item in reports}
