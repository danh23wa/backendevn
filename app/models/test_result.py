from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import String, Text, Date, DateTime, ForeignKey, Numeric, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base

class TestResult(Base):
    __tablename__ = "test_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    sample_id: Mapped[int] = mapped_column(ForeignKey("samples.id", ondelete="CASCADE"), index=True)
    test_type: Mapped[str] = mapped_column(String(100), index=True)
    test_date: Mapped[date | None] = mapped_column(Date)
    age_days: Mapped[int | None] = mapped_column()
    value: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    unit: Mapped[str | None] = mapped_column(String(50))
    target_value: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    result_status: Mapped[str | None] = mapped_column(String(50), index=True)
    notes: Mapped[str | None] = mapped_column(Text)
    raw_data: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    sample = relationship("Sample", back_populates="test_results")
