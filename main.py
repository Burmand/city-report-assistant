# The API and the small page for city reports
# Start: python -m uvicorn main:app
from collections.abc import Iterator
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Annotated

import httpx
import joblib
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from city_reports.categories import MERGED_CATEGORIES
from city_reports.prompts import PROMPTS
from city_reports.settings import CATEGORY_MODEL_FILE, FINAL_PROMPT
from city_reports.suggest import Suggestion, suggest
from database import get_session
from models import Report
from schemas import Message, ReportCreate, ReportResponse

PAGE = Path(__file__).with_name("page.html")

app = FastAPI(title="City report assistant")


# Load the category model only once, at the first report
@lru_cache
def load_category_model():
    return joblib.load(CATEGORY_MODEL_FILE)


def get_category_model():
    try:
        return load_category_model()
    except FileNotFoundError:
        raise HTTPException(503, "Train the category model first: python -m city_reports.train_category_model")


def get_llm_client() -> Iterator[httpx.Client]:
    # The first answer is slow because the model must be loaded
    with httpx.Client(timeout=180) as client:
        yield client


# FastAPI calls these functions when an endpoint needs them. Tests can replace them
SessionDependency = Annotated[Session, Depends(get_session)]
CategoryModel = Annotated[object, Depends(get_category_model)]
LlmClient = Annotated[httpx.Client, Depends(get_llm_client)]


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


# Fill in the form, but save nothing. A person must confirm it first
@app.post("/suggestions")
def create_suggestion(data: Message, category_model: CategoryModel, client: LlmClient) -> Suggestion:
    return suggest(data.message, category_model, client, PROMPTS[FINAL_PROMPT])


# Save a report after a person has confirmed it
@app.post("/reports", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def create_report(data: ReportCreate, session: SessionDependency) -> Report:
    report = Report(**data.model_dump(), reported_at=datetime.now(timezone.utc))
    session.add(report)
    session.commit()
    # Reload the row, because PostgreSQL chose the ID
    session.refresh(report)
    return report
