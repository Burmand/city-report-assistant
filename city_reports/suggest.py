# Fill in the form for one new report. A person checks and confirms it afterwards
import httpx
from pydantic import BaseModel

from city_reports.clean_text import clean_text
from city_reports.llm import Form, fill_form


class Suggestion(BaseModel):
    category: str
    place: str | None
    danger: str | None
    # Reasons why a person must look at this form more carefully. Empty means a clear report
    check: list[str]


def reasons_to_check(category: str, form: Form) -> list[str]:
    check = list(form.problems)
    # On the tuning reports the category was right much more often when both methods agreed
    if form.category is not None and form.category != category:
        check.append("category not sure")
    if form.danger == "yes":
        check.append("possible danger")
    elif form.danger == "not clear":
        check.append("danger not clear")
    return check


# The simple method suggests the category, because it was better on the tuning reports
# The language model fills in the place and the danger
def suggest(message: str, category_model, client: httpx.Client, instructions: str) -> Suggestion:
    # Both methods were measured on cleaned texts, so they get a cleaned text here too
    text = clean_text(message)
    category = str(category_model.predict([text])[0])

    try:
        form = fill_form(client, instructions, text)
    except httpx.HTTPError:
        # The page still works without the language model. The person fills in the empty fields
        form = Form(place=None, danger=None, category=None, problems=["language model not available"])

    return Suggestion(
        category=category, place=form.place, danger=form.danger, check=reasons_to_check(category, form)
    )
