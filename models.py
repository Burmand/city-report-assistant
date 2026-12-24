# Define how application data is stored in PostgreSQL tables
from datetime import datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


# One saved report with its finished form
class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    message: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(100))
    # Empty if the text names no place
    place: Mapped[str | None] = mapped_column(String(300))
    danger: Mapped[str] = mapped_column(String(20))
    # False if n8n saved the report directly, because there was nothing to check
    checked_by_person: Mapped[bool]
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
