from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import String, Text, Date, DateTime, ForeignKey, Numeric, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base

class Sample(Base):
    __tablename__ = "samples"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    sample_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    batch_code: Mapped[str | None] = mapped_column(String(100), index=True)
    concrete_grade: Mapped[str | None] = mapped_column(String(50))
    sample_type: Mapped[str | None] = mapped_column(String(100))
    casting_date: Mapped[date | None] = mapped_column(Date)
    curing_method: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    project = relationship("Project", back_populates="samples")
    test_results = relationship("TestResult", back_populates="sample", cascade="all, delete-orphan")
