# Small local page to label reports by hand
# Start: python -m city_reports.label_app
# Then open http://127.0.0.1:8010
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from city_reports.categories import MERGED_CATEGORIES
from city_reports.files import read_json, read_lines, write_json
from city_reports.settings import LABEL_DIR

PAGE = Path(__file__).with_name("label_page.html")

ReportSet = Literal["practice", "test"]


class Label(BaseModel):
    # The exact words from the text, or null if the text names no place
    place: str | None = Field(min_length=1)
    danger: Literal["yes", "no", "not clear"]
    # The city's category, or a better one
    category: str
    note: str = Field(default="", max_length=500)


def create_app(label_dir: Path) -> FastAPI:
    app = FastAPI()

    def load_labels(report_set: ReportSet) -> dict:
        return read_json(label_dir / f"{report_set}_labels.json", default={})

    @app.get("/")
    def page() -> FileResponse:
        return FileResponse(PAGE)

    @app.get("/api/{report_set}")
    def get_reports(report_set: ReportSet) -> dict:
        # The address of the city is not shown, because the place must come from the text
        shown_fields = ["id", "reported_at", "text", "category", "city_category"]
        reports = read_lines(label_dir / f"{report_set}_reports.jsonl")
        return {
            "categories": list(MERGED_CATEGORIES),
            "reports": [{field: report[field] for field in shown_fields} for report in reports],
            "labels": load_labels(report_set),
        }

    @app.put("/api/{report_set}/{report_id}")
    def save_label(report_set: ReportSet, report_id: str, label: Label) -> dict:
        reports = read_lines(label_dir / f"{report_set}_reports.jsonl")
        report = next((report for report in reports if report["id"] == report_id), None)
        if report is None:
            raise HTTPException(404, "Unknown report")
        if label.place is not None and label.place not in report["text"]:
            raise HTTPException(422, "The place must be copied exactly from the text")
        if label.category not in MERGED_CATEGORIES:
            raise HTTPException(422, "Unknown category")

        # Every label is saved at once, so nothing is lost if the page is closed
        labels = load_labels(report_set)
        labels[report_id] = {
            **label.model_dump(),
            "category_changed": label.category != report["category"],
            "labelled_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        write_json(label_dir / f"{report_set}_labels.json", labels)
        return labels[report_id]

    return app


if __name__ == "__main__":
    # 127.0.0.1 means that only this computer can open the page
    uvicorn.run(create_app(LABEL_DIR), host="127.0.0.1", port=8010, log_level="warning")
