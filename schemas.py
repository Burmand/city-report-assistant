# Define and validate structured data used by the application and API
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from city_reports.categories import MERGED_CATEGORIES


def check_category(category: str) -> str:
    if category not in MERGED_CATEGORIES:
        raise ValueError("Unknown category")
    return category


# The API and the MCP server use the same limits
MessageText = Annotated[str, Field(min_length=10, max_length=5000)]
Danger = Literal["yes", "no", "not clear"]


# A new message from a citizen
class Message(BaseModel):
    message: MessageText


# The finished form
class ReportCreate(Message):
    category: Annotated[str, AfterValidator(check_category)]
    place: str | None = Field(default=None, min_length=1, max_length=300)
    danger: Danger
    checked_by_person: bool


# The saved report that the API returns
class ReportResponse(ReportCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reported_at: datetime
