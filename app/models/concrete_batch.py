from datetime import datetime
from decimal import Decimal
from sqlalchemy import String, Text, DateTime, ForeignKey, Numeric, JSON, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base

class ConcreteBatch(Base):
    __tablename__ = "concrete_batches"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    batch_code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    mix_code: Mapped[str | None] = mapped_column(String(100))
    concrete_grade: Mapped[str | None] = mapped_column(String(50), index=True)
    slump_target: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    slump_actual: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    volume_m3: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    cement_kg: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    water_l: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    sand_kg: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    stone_kg: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    admixture_kg: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    status: Mapped[str] = mapped_column(String(50), default="created", index=True)
    notes: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict | None] = mapped_column("metadata", JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    project = relationship("Project", back_populates="concrete_batches")
