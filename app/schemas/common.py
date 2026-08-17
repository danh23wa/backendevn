from datetime import date, datetime
from decimal import Decimal
from typing import Any
from pydantic import BaseModel, ConfigDict

class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

class ProjectSummary(BaseModel):
    project_id: int
    project_code: str
    project_name: str
    sample_count: int
    batch_count: int
    test_result_count: int

class ProjectCreate(BaseModel):
    code: str
    name: str
    description: str | None = None
    status: str = "active"

class ProjectRead(ProjectCreate, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime

class DocumentCreate(BaseModel):
    project_id: int | None = None
    title: str
    file_name: str | None = None
    file_path: str | None = None
    mime_type: str | None = None
    content: str | None = None
    metadata_json: dict | None = None

class DocumentRead(DocumentCreate, ORMModel):
    id: int
    created_at: datetime

class SampleCreate(BaseModel):
    project_id: int
    sample_code: str
    batch_code: str | None = None
    concrete_grade: str | None = None
    sample_type: str | None = None
    casting_date: date | None = None
    curing_method: str | None = None
    notes: str | None = None
    metadata_json: dict | None = None

class SampleRead(SampleCreate, ORMModel):
    id: int
    created_at: datetime

class TestResultCreate(BaseModel):
    sample_id: int
    test_type: str
    test_date: date | None = None
    age_days: int | None = None
    value: Decimal | None = None
    unit: str | None = None
    target_value: Decimal | None = None
    result_status: str | None = None
    notes: str | None = None
    raw_data: dict | None = None

class TestResultRead(TestResultCreate, ORMModel):
    id: int
    created_at: datetime

class ConcreteBatchCreate(BaseModel):
    project_id: int
    batch_code: str
    mix_code: str | None = None
    concrete_grade: str | None = None
    slump_target: Decimal | None = None
    slump_actual: Decimal | None = None
    volume_m3: Decimal | None = None
    cement_kg: Decimal | None = None
    water_l: Decimal | None = None
    sand_kg: Decimal | None = None
    stone_kg: Decimal | None = None
    admixture_kg: Decimal | None = None
    status: str = "created"
    notes: str | None = None
    metadata_json: dict | None = None

class ConcreteBatchRead(ConcreteBatchCreate, ORMModel):
    id: int
    created_at: datetime

class ConversationCreate(BaseModel):
    project_id: int | None = None
    title: str | None = None
    status: str = "active"

class ConversationRead(ConversationCreate, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime

class MessageCreate(BaseModel):
    conversation_id: int
    role: str
    content: str
    model: str | None = None
    tool_name: str | None = None
    metadata_json: dict | None = None

class MessageRead(MessageCreate, ORMModel):
    id: int
    created_at: datetime

class FeedbackCreate(BaseModel):
    message_id: int
    rating: str
    comment: str | None = None
    correction: str | None = None
    metadata_json: dict | None = None

class FeedbackRead(FeedbackCreate, ORMModel):
    id: int
    created_at: datetime

class ToolCreate(BaseModel):
    name: str
    description: str | None = None
    tool_type: str = "python"
    schema_json: dict | None = None
    implementation: str | None = None
    is_active: bool = True
    version: str = "1.0.0"

class ToolRead(ToolCreate, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime
