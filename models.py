# Define how application data is stored in PostgreSQL tables
from datetime import datetime
from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from database import Base

# Define complaints table and its columns
class Complaint(Base):
    __tablename__ = "complaints"

    id:Mapped[int] = mapped_column(primary_key=True)
    account_id:Mapped[str] = mapped_column(String(100))
    message:Mapped[str] = mapped_column(Text)
    region:Mapped[str] = mapped_column(String(100))
    affected_service:Mapped[str] = mapped_column(String(100))
    reported_at:Mapped[datetime] = mapped_column(DateTime(timezone=True))