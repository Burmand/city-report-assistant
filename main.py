# The API and the small page for city reports
# Start: python -m uvicorn main:app
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from city_reports.categories import MERGED_CATEGORIES
from city_reports.suggest import Suggestion, suggest
from database import get_session
from models import Report
from schemas import Message, ReportCreate, ReportResponse

PAGE = Path(__file__).with_name("page.html")

app = FastAPI(title="City report assistant")


# FastAPI calls get_session when an endpoint needs the database. Tests can replace it
SessionDependency = Annotated[Session, Depends(get_session)]


# Check whether the API is running
@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def page() -> FileResponse:
    return FileResponse(PAGE)


@app.get("/categories")
def categories() -> list[str]:
    return list(MERGED_CATEGORIES)


# Fill in the form, but save nothing
@app.post("/suggestions")
def create_suggestion(data: Message) -> Suggestion:
    try:
        return suggest(data.message)
    except FileNotFoundError:
        raise HTTPException(503, "Install Node.js first. The app uses the JavaScript code of the demo.")


# Save a finished form. The caller must say whether a person has checked it
@app.post("/reports", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def create_report(data: ReportCreate, session: SessionDependency) -> Report:
    report = Report(**data.model_dump(), reported_at=datetime.now(timezone.utc))
    session.add(report)
    session.commit()
    # Reload the row, because PostgreSQL chose the ID
    session.refresh(report)
    return report
