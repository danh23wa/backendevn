from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.concrete_batch import ConcreteBatch
from app.models.document import Document
from app.models.project import Project
from app.models.sample import Sample
from app.models.test_result import TestResult


async def find_projects(
    db: AsyncSession,
    project_id: int | None = None,
    code: str | None = None,
    name: str | None = None,
) -> list[dict[str, Any]]:
    stmt = select(Project)
    if project_id is not None:
        stmt = stmt.where(Project.id == project_id)
    if code:
        stmt = stmt.where(Project.code == code)
    if name:
        stmt = stmt.where(Project.name.ilike(f"%{name}%"))
    stmt = stmt.order_by(Project.id.desc())
    result = await db.execute(stmt)
    rows = result.scalars().all()
    return [
        {
            "id": row.id,
            "code": row.code,
            "name": row.name,
            "description": row.description,
            "status": row.status,
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
        for row in rows
    ]


async def find_concrete_batches(
    db: AsyncSession,
    project_id: int | None = None,
    concrete_grade: str | None = None,
    status: str | None = None,
    batch_code: str | None = None,
) -> list[dict[str, Any]]:
    stmt = select(ConcreteBatch)
    if project_id is not None:
        stmt = stmt.where(ConcreteBatch.project_id == project_id)
    if concrete_grade:
        stmt = stmt.where(ConcreteBatch.concrete_grade == concrete_grade)
    if status:
        stmt = stmt.where(ConcreteBatch.status == status)
    if batch_code:
        stmt = stmt.where(ConcreteBatch.batch_code == batch_code)
    stmt = stmt.order_by(ConcreteBatch.id.desc())
    result = await db.execute(stmt)
    rows = result.scalars().all()
    return [
        {
            "id": row.id,
            "project_id": row.project_id,
            "batch_code": row.batch_code,
            "mix_code": row.mix_code,
            "concrete_grade": row.concrete_grade,
            "slump_target": str(row.slump_target) if row.slump_target is not None else None,
            "slump_actual": str(row.slump_actual) if row.slump_actual is not None else None,
            "status": row.status,
            "notes": row.notes,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]


async def find_samples(
    db: AsyncSession,
    project_id: int | None = None,
    concrete_grade: str | None = None,
    batch_code: str | None = None,
    sample_type: str | None = None,
    casting_date: date | None = None,
) -> list[dict[str, Any]]:
    stmt = select(Sample)
    if project_id is not None:
        stmt = stmt.where(Sample.project_id == project_id)
    if concrete_grade:
        stmt = stmt.where(Sample.concrete_grade == concrete_grade)
    if batch_code:
        stmt = stmt.where(Sample.batch_code == batch_code)
    if sample_type:
        stmt = stmt.where(Sample.sample_type == sample_type)
    if casting_date:
        stmt = stmt.where(Sample.casting_date == casting_date)
    stmt = stmt.order_by(Sample.id.desc())
    result = await db.execute(stmt)
    rows = result.scalars().all()
    return [
        {
            "id": row.id,
            "project_id": row.project_id,
            "sample_code": row.sample_code,
            "batch_code": row.batch_code,
            "concrete_grade": row.concrete_grade,
            "sample_type": row.sample_type,
            "casting_date": row.casting_date.isoformat() if row.casting_date else None,
            "curing_method": row.curing_method,
            "notes": row.notes,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]


async def find_test_results(
    db: AsyncSession,
    sample_id: int | None = None,
    test_type: str | None = None,
    result_status: str | None = None,
    age_days: int | None = None,
) -> list[dict[str, Any]]:
    stmt = select(TestResult)
    if sample_id is not None:
        stmt = stmt.where(TestResult.sample_id == sample_id)
    if test_type:
        stmt = stmt.where(TestResult.test_type == test_type)
    if result_status:
        stmt = stmt.where(TestResult.result_status == result_status)
    if age_days is not None:
        stmt = stmt.where(TestResult.age_days == age_days)
    stmt = stmt.order_by(TestResult.id.desc())
    result = await db.execute(stmt)
    rows = result.scalars().all()
    return [
        {
            "id": row.id,
            "sample_id": row.sample_id,
            "test_type": row.test_type,
            "test_date": row.test_date.isoformat() if row.test_date else None,
            "age_days": row.age_days,
            "value": str(row.value) if row.value is not None else None,
            "unit": row.unit,
            "target_value": str(row.target_value) if row.target_value is not None else None,
            "result_status": row.result_status,
            "notes": row.notes,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]


async def get_project_summary(db: AsyncSession, project_id: int) -> dict[str, Any]:
    project = await db.get(Project, project_id)
    if not project:
        raise ValueError("Project not found")

    sample_count = await db.scalar(
        select(func.count()).select_from(Sample).where(Sample.project_id == project_id)
    )
    batch_count = await db.scalar(
        select(func.count()).select_from(ConcreteBatch).where(ConcreteBatch.project_id == project_id)
    )
    test_result_count = await db.scalar(
        select(func.count())
        .select_from(TestResult)
        .join(Sample, Sample.id == TestResult.sample_id)
        .where(Sample.project_id == project_id)
    )

    return {
        "project_id": project.id,
        "project_code": project.code,
        "project_name": project.name,
        "sample_count": sample_count or 0,
        "batch_count": batch_count or 0,
        "test_result_count": test_result_count or 0,
    }


async def find_missing_28d_results(
    db: AsyncSession,
    project_id: int | None = None,
) -> list[dict[str, Any]]:
    missing_subquery = (
        select(TestResult.sample_id)
        .where(TestResult.test_type == "compressive_strength")
        .where(TestResult.age_days == 28)
    )
    stmt = select(Sample).where(Sample.id.not_in(missing_subquery))
    if project_id is not None:
        stmt = stmt.where(Sample.project_id == project_id)
    stmt = stmt.order_by(Sample.id.desc())
    result = await db.execute(stmt)
    rows = result.scalars().all()
    return [
        {
            "id": row.id,
            "project_id": row.project_id,
            "sample_code": row.sample_code,
            "batch_code": row.batch_code,
            "concrete_grade": row.concrete_grade,
            "sample_type": row.sample_type,
            "casting_date": row.casting_date.isoformat() if row.casting_date else None,
        }
        for row in rows
    ]


async def find_documents_for_project(
    db: AsyncSession,
    project_id: int,
) -> list[dict[str, Any]]:
    stmt = select(Document).where(Document.project_id == project_id).order_by(Document.id.desc())
    result = await db.execute(stmt)
    rows = result.scalars().all()
    return [
        {
            "id": row.id,
            "project_id": row.project_id,
            "title": row.title,
            "file_name": row.file_name,
            "mime_type": row.mime_type,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
        for row in rows
    ]
