# Fill in the form for one new report. A person checks and confirms it afterwards
# The app uses the code and the models of the online demo. They choose the category better than the language model,
# and they find almost as many dangers with far fewer false alarms
from pydantic import BaseModel

from city_reports.browser_code import NO_TOPIC, classify_in_node
from city_reports.clean_text import clean_text

# From this score on, the category was right in 96 % of the tuning reports
SURE_FROM = 0.8
# In a test with training reports, the demo missed 54 of 539 dangers. 41 of them had at least this score,
# so the app calls them "not clear" and a person looks at them. That happens for one in seven reports
NOT_CLEAR_FROM = 0.15


class Suggestion(BaseModel):
    category: str
    place: str | None
    danger: str
    # Reasons why a person must look at this form more carefully. Empty means a clear report
    check: list[str]


def suggest(message: str) -> Suggestion:
    # The models were measured on cleaned texts, so they get a cleaned text here too
    [form] = classify_in_node([clean_text(message)])
    return make_suggestion(form)


def make_suggestion(form: dict) -> Suggestion:
    best = form["results"][0]
    check = []
    if best["category"] == NO_TOPIC:
        check.append("no fitting category found")
    elif best["score"] < SURE_FROM:
        check.append("category not sure")
    # "Vor der Mensa" is not enough for the city, so a person must add the street or the town
    place = form["place"] if form["placeHasName"] else None
    if place is None:
        check.append("no place found")
    danger = form["danger"]
    if danger == "yes":
        check.append("possible danger")
    elif form["dangerScore"] >= NOT_CLEAR_FROM:
        danger = "not clear"
        check.append("danger not clear")
    # The form needs one of the 17 categories
    category = next(item["category"] for item in form["results"] if item["category"] != NO_TOPIC)
    return Suggestion(category=category, place=place, danger=danger, check=check)
