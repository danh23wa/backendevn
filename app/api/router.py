from datetime import date
import time

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.database import get_db
from app.models.concrete_batch import ConcreteBatch
from app.models.conversation import Conversation
from app.models.document import Document
from app.models.feedback import Feedback
from app.models.message import Message
from app.models.project import Project
from app.models.sample import Sample
from app.models.test_result import TestResult
from app.models.tool import Tool
from app.schemas.common import (
    ConcreteBatchCreate,
    ConcreteBatchRead,
    ConversationCreate,
    ConversationRead,
    DocumentCreate,
    DocumentRead,
    FeedbackCreate,
    FeedbackRead,
    MessageCreate,
    MessageRead,
    ProjectCreate,
    ProjectRead,
    ProjectSummary,
    SampleCreate,
    SampleRead,
    TestResultCreate,
    TestResultRead,
    ToolCreate,
    ToolRead,
)

api_router = APIRouter()


@api_router.post("/ai/query", tags=["ai"])
async def ai_query(
    prompt: str = Body(..., embed=False, description="Natural-language question sent to the AI model."),
    system_prompt: str | None = Body(default=None, description="Optional system instructions for the AI."),
):
    try:
        from app.services.ai_client import AIClient

        client = AIClient(settings)
        answer = await client.chat(prompt=prompt, system_prompt=system_prompt)
        return {
            "ok": True,
            "provider": settings.ai_provider,
            "model": settings.ai_model,
            "answer": answer,
        }
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@api_router.post("/ai/query-with-tools", tags=["ai"])
async def ai_query_with_tools(
    prompt: str = Body(..., embed=False, description="Natural-language question to be processed by AI with tools."),
    db: AsyncSession = Depends(get_db),
):
    """
    Query using AI Tool Calling with history tracking:
    1. AI analyzes the question
    2. AI chooses an appropriate tool or answers directly
    3. If tool selected, it's executed with DB context
    4. Result is saved to history for analytics
    """
    start_time = time.time()
    execution_status = "success"
    error_message = None
    tool_result = None
    final_answer = ""
    ai_reasoning = ""
    tool_selected = None
    tool_params = None
    sql_query = None

    try:
        from app.services.ai_client import AIClient
        from app.services.ai_planner import AIPlannerService
        from app.services.tool_executor import ToolExecutor
        from app.services.query_history_service import QueryHistoryService

        # Step 1: AI analyzes question and creates a plan
        ai_client = AIClient(settings)
        planner = AIPlannerService(settings, ai_client)
        plan = await planner.plan(prompt)

        ai_reasoning = plan.reasoning
        tool_selected = plan.tool_name
        tool_params = plan.params

        # Step 2: If tool was selected, execute it
        if plan.tool_name:
            executor = ToolExecutor(db)
            tool_result = await executor.execute(plan.tool_name, plan.params)
            # Extract SQL if using execute_sql_query tool
            if plan.tool_name == "execute_sql_query" and "query" in plan.params:
                sql_query = plan.params["query"]
            final_answer = str(tool_result)
        else:
            final_answer = ai_reasoning

        # Calculate response time
        response_time_ms = int((time.time() - start_time) * 1000)

        # Step 3: Save to history
        await QueryHistoryService.save_query(
            db=db,
            user_question=prompt,
            ai_reasoning=ai_reasoning,
            provider=settings.ai_provider,
            model=settings.ai_model,
            tool_selected=tool_selected,
            tool_params=tool_params,
            sql_query=sql_query,
            tool_result=tool_result,
            final_answer=final_answer,
            execution_status=execution_status,
            error_message=error_message,
            response_time_ms=response_time_ms,
        )

        # Step 4: Return response
        return {
            "ok": True,
            "provider": settings.ai_provider,
            "model": settings.ai_model,
            "user_question": prompt,
            "ai_reasoning": ai_reasoning,
            "tool_selected": tool_selected,
            "tool_params": tool_params if tool_selected else None,
            "tool_result": tool_result,
            "response_time_ms": response_time_ms,
        }

    except Exception as exc:
        execution_status = "error"
        error_message = str(exc)
        response_time_ms = int((time.time() - start_time) * 1000)

        # Save error to history
        try:
            from app.services.query_history_service import QueryHistoryService
            await QueryHistoryService.save_query(
                db=db,
                user_question=prompt,
                ai_reasoning=ai_reasoning,
                provider=settings.ai_provider,
                model=settings.ai_model,
                tool_selected=tool_selected,
                tool_params=tool_params,
                sql_query=sql_query,
                tool_result=None,
                final_answer="",
                execution_status=execution_status,
                error_message=error_message,
                response_time_ms=response_time_ms,
            )
        except Exception:
            pass  # Silently fail history saving if it fails

        raise HTTPException(status_code=400, detail=str(exc)) from exc


async def get_or_404(db: AsyncSession, model, obj_id: int, label: str):
    obj = await db.get(model, obj_id)
    if obj is None:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return obj


# ============ AI Analytics Endpoints ============

@api_router.get("/ai/history", tags=["ai-analytics"])
async def get_query_history(
    limit: int = Query(100, ge=1, le=1000),
    tool: str | None = Query(None),
    status: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """Get query history for analysis"""
    from app.services.query_history_service import QueryHistoryService

    history = await QueryHistoryService.get_query_history(
        db=db, limit=limit, tool_selected=tool, execution_status=status
    )
    return {
        "ok": True,
        "total": len(history),
        "queries": [
            {
                "id": h.id,
                "question": h.user_question,
                "answer": h.final_answer,
                "tool": h.tool_selected,
                "status": h.execution_status,
                "error_message": h.error_message,
                "response_time_ms": h.response_time_ms,
                "created_at": h.created_at.isoformat(),
            }
            for h in history
        ],
    }


@api_router.get("/ai/stats/tools", tags=["ai-analytics"])
async def get_tool_statistics(db: AsyncSession = Depends(get_db)):
    """Get statistics on tool usage"""
    from app.services.query_history_service import QueryHistoryService

    stats = await QueryHistoryService.get_tool_statistics(db=db)
    return {
        "ok": True,
        "total_tools": len(stats),
        "tools": stats,
    }


@api_router.get("/ai/stats/popular-questions", tags=["ai-analytics"])
async def get_popular_questions(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Get most frequently asked questions"""
    from app.services.query_history_service import QueryHistoryService

    questions = await QueryHistoryService.get_popular_questions(db=db, limit=limit)
    return {
        "ok": True,
        "total": len(questions),
        "questions": questions,
    }


@api_router.get("/ai/stats/errors", tags=["ai-analytics"])
async def get_error_statistics(db: AsyncSession = Depends(get_db)):
    """Get error statistics"""
    from app.services.query_history_service import QueryHistoryService

    stats = await QueryHistoryService.get_error_statistics(db=db)
    return {
        "ok": True,
        "stats": stats,
    }


@api_router.get("/projects", response_model=list[ProjectRead], tags=["projects"])
async def list_projects(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).order_by(Project.id.desc()))
    return result.scalars().all()

@api_router.post("/projects", response_model=ProjectRead, status_code=201, tags=["projects"])
async def create_project(payload: ProjectCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.scalar(select(Project).where(Project.code == payload.code))
    if existing:
        raise HTTPException(status_code=409, detail="Project code already exists")
    project = Project(**payload.model_dump())
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project

@api_router.get("/projects/{project_id}", response_model=ProjectRead, tags=["projects"])
async def get_project(project_id: int, db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Project, project_id, "Project")

@api_router.get("/projects/{project_id}/summary", response_model=ProjectSummary, tags=["projects"])
async def get_project_summary(project_id: int, db: AsyncSession = Depends(get_db)):
    project = await get_or_404(db, Project, project_id, "Project")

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

@api_router.put("/projects/{project_id}", response_model=ProjectRead, tags=["projects"])
async def update_project(project_id: int, payload: ProjectCreate, db: AsyncSession = Depends(get_db)):
    project = await get_or_404(db, Project, project_id, "Project")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    await db.commit()
    await db.refresh(project)
    return project

@api_router.delete("/projects/{project_id}", tags=["projects"])
async def delete_project(project_id: int, db: AsyncSession = Depends(get_db)):
    project = await get_or_404(db, Project, project_id, "Project")
    await db.delete(project)
    await db.commit()
    return {"message": "Project deleted", "id": project_id}

@api_router.get("/documents", response_model=list[DocumentRead], tags=["documents"])
async def list_documents(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).order_by(Document.id.desc()))
    return result.scalars().all()

@api_router.post("/documents", response_model=DocumentRead, status_code=201, tags=["documents"])
async def create_document(payload: DocumentCreate, db: AsyncSession = Depends(get_db)):
    document = Document(**payload.model_dump())
    db.add(document)
    await db.commit()
    await db.refresh(document)
    return document

@api_router.get("/documents/{document_id}", response_model=DocumentRead, tags=["documents"])
async def get_document(document_id: int, db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Document, document_id, "Document")

@api_router.put("/documents/{document_id}", response_model=DocumentRead, tags=["documents"])
async def update_document(document_id: int, payload: DocumentCreate, db: AsyncSession = Depends(get_db)):
    document = await get_or_404(db, Document, document_id, "Document")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(document, field, value)
    await db.commit()
    await db.refresh(document)
    return document

@api_router.delete("/documents/{document_id}", tags=["documents"])
async def delete_document(document_id: int, db: AsyncSession = Depends(get_db)):
    document = await get_or_404(db, Document, document_id, "Document")
    await db.delete(document)
    await db.commit()
    return {"message": "Document deleted", "id": document_id}

@api_router.get("/samples", response_model=list[SampleRead], tags=["samples"])
async def list_samples(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Sample).order_by(Sample.id.desc()))
    return result.scalars().all()

@api_router.get("/samples/search", response_model=list[SampleRead], tags=["samples"])
async def search_samples(
    project_id: int | None = Query(default=None),
    concrete_grade: str | None = Query(default=None),
    batch_code: str | None = Query(default=None),
    sample_type: str | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Sample)

    if project_id is not None:
        stmt = stmt.where(Sample.project_id == project_id)
    if concrete_grade:
        stmt = stmt.where(Sample.concrete_grade == concrete_grade)
    if batch_code:
        stmt = stmt.where(Sample.batch_code == batch_code)
    if sample_type:
        stmt = stmt.where(Sample.sample_type == sample_type)
    if date_from:
        stmt = stmt.where(Sample.casting_date >= date_from)
    if date_to:
        stmt = stmt.where(Sample.casting_date <= date_to)

    stmt = stmt.order_by(Sample.id.desc())
    result = await db.execute(stmt)
    return result.scalars().all()

@api_router.get("/samples/missing-28d", response_model=list[SampleRead], tags=["samples"])
async def list_missing_28d_samples(
    project_id: int | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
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
    return result.scalars().all()

@api_router.post("/samples", response_model=SampleRead, status_code=201, tags=["samples"])
async def create_sample(payload: SampleCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.scalar(select(Sample).where(Sample.sample_code == payload.sample_code))
    if existing:
        raise HTTPException(status_code=409, detail="Sample code already exists")
    sample = Sample(**payload.model_dump())
    db.add(sample)
    await db.commit()
    await db.refresh(sample)
    return sample

@api_router.get("/samples/{sample_id}", response_model=SampleRead, tags=["samples"])
async def get_sample(sample_id: int, db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Sample, sample_id, "Sample")

@api_router.put("/samples/{sample_id}", response_model=SampleRead, tags=["samples"])
async def update_sample(sample_id: int, payload: SampleCreate, db: AsyncSession = Depends(get_db)):
    sample = await get_or_404(db, Sample, sample_id, "Sample")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(sample, field, value)
    await db.commit()
    await db.refresh(sample)
    return sample

@api_router.delete("/samples/{sample_id}", tags=["samples"])
async def delete_sample(sample_id: int, db: AsyncSession = Depends(get_db)):
    sample = await get_or_404(db, Sample, sample_id, "Sample")
    await db.delete(sample)
    await db.commit()
    return {"message": "Sample deleted", "id": sample_id}

@api_router.get("/test-results", response_model=list[TestResultRead], tags=["test-results"])
async def list_test_results(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(TestResult).order_by(TestResult.id.desc()))
    return result.scalars().all()

@api_router.post("/test-results", response_model=TestResultRead, status_code=201, tags=["test-results"])
async def create_test_result(payload: TestResultCreate, db: AsyncSession = Depends(get_db)):
    test_result = TestResult(**payload.model_dump())
    db.add(test_result)
    await db.commit()
    await db.refresh(test_result)
    return test_result

@api_router.get("/test-results/{test_result_id}", response_model=TestResultRead, tags=["test-results"])
async def get_test_result(test_result_id: int, db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, TestResult, test_result_id, "Test result")

@api_router.put("/test-results/{test_result_id}", response_model=TestResultRead, tags=["test-results"])
async def update_test_result(test_result_id: int, payload: TestResultCreate, db: AsyncSession = Depends(get_db)):
    test_result = await get_or_404(db, TestResult, test_result_id, "Test result")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(test_result, field, value)
    await db.commit()
    await db.refresh(test_result)
    return test_result

@api_router.delete("/test-results/{test_result_id}", tags=["test-results"])
async def delete_test_result(test_result_id: int, db: AsyncSession = Depends(get_db)):
    test_result = await get_or_404(db, TestResult, test_result_id, "Test result")
    await db.delete(test_result)
    await db.commit()
    return {"message": "Test result deleted", "id": test_result_id}

@api_router.get("/concrete-batches", response_model=list[ConcreteBatchRead], tags=["concrete-batches"])
async def list_concrete_batches(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ConcreteBatch).order_by(ConcreteBatch.id.desc()))
    return result.scalars().all()

@api_router.post("/concrete-batches", response_model=ConcreteBatchRead, status_code=201, tags=["concrete-batches"])
async def create_concrete_batch(payload: ConcreteBatchCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.scalar(select(ConcreteBatch).where(ConcreteBatch.batch_code == payload.batch_code))
    if existing:
        raise HTTPException(status_code=409, detail="Concrete batch code already exists")
    concrete_batch = ConcreteBatch(**payload.model_dump())
    db.add(concrete_batch)
    await db.commit()
    await db.refresh(concrete_batch)
    return concrete_batch

@api_router.get("/concrete-batches/{concrete_batch_id}", response_model=ConcreteBatchRead, tags=["concrete-batches"])
async def get_concrete_batch(concrete_batch_id: int, db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, ConcreteBatch, concrete_batch_id, "Concrete batch")

@api_router.put("/concrete-batches/{concrete_batch_id}", response_model=ConcreteBatchRead, tags=["concrete-batches"])
async def update_concrete_batch(concrete_batch_id: int, payload: ConcreteBatchCreate, db: AsyncSession = Depends(get_db)):
    concrete_batch = await get_or_404(db, ConcreteBatch, concrete_batch_id, "Concrete batch")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(concrete_batch, field, value)
    await db.commit()
    await db.refresh(concrete_batch)
    return concrete_batch

@api_router.delete("/concrete-batches/{concrete_batch_id}", tags=["concrete-batches"])
async def delete_concrete_batch(concrete_batch_id: int, db: AsyncSession = Depends(get_db)):
    concrete_batch = await get_or_404(db, ConcreteBatch, concrete_batch_id, "Concrete batch")
    await db.delete(concrete_batch)
    await db.commit()
    return {"message": "Concrete batch deleted", "id": concrete_batch_id}

@api_router.get("/conversations", response_model=list[ConversationRead], tags=["conversations"])
async def list_conversations(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Conversation).order_by(Conversation.id.desc()))
    return result.scalars().all()

@api_router.post("/conversations", response_model=ConversationRead, status_code=201, tags=["conversations"])
async def create_conversation(payload: ConversationCreate, db: AsyncSession = Depends(get_db)):
    conversation = Conversation(**payload.model_dump())
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)
    return conversation

@api_router.get("/conversations/{conversation_id}", response_model=ConversationRead, tags=["conversations"])
async def get_conversation(conversation_id: int, db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Conversation, conversation_id, "Conversation")

@api_router.put("/conversations/{conversation_id}", response_model=ConversationRead, tags=["conversations"])
async def update_conversation(conversation_id: int, payload: ConversationCreate, db: AsyncSession = Depends(get_db)):
    conversation = await get_or_404(db, Conversation, conversation_id, "Conversation")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(conversation, field, value)
    await db.commit()
    await db.refresh(conversation)
    return conversation

@api_router.delete("/conversations/{conversation_id}", tags=["conversations"])
async def delete_conversation(conversation_id: int, db: AsyncSession = Depends(get_db)):
    conversation = await get_or_404(db, Conversation, conversation_id, "Conversation")
    await db.delete(conversation)
    await db.commit()
    return {"message": "Conversation deleted", "id": conversation_id}

@api_router.get("/messages", response_model=list[MessageRead], tags=["messages"])
async def list_messages(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Message).order_by(Message.id.desc()))
    return result.scalars().all()

@api_router.post("/messages", response_model=MessageRead, status_code=201, tags=["messages"])
async def create_message(payload: MessageCreate, db: AsyncSession = Depends(get_db)):
    message = Message(**payload.model_dump())
    db.add(message)
    await db.commit()
    await db.refresh(message)
    return message

@api_router.get("/messages/{message_id}", response_model=MessageRead, tags=["messages"])
async def get_message(message_id: int, db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Message, message_id, "Message")

@api_router.put("/messages/{message_id}", response_model=MessageRead, tags=["messages"])
async def update_message(message_id: int, payload: MessageCreate, db: AsyncSession = Depends(get_db)):
    message = await get_or_404(db, Message, message_id, "Message")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(message, field, value)
    await db.commit()
    await db.refresh(message)
    return message

@api_router.delete("/messages/{message_id}", tags=["messages"])
async def delete_message(message_id: int, db: AsyncSession = Depends(get_db)):
    message = await get_or_404(db, Message, message_id, "Message")
    await db.delete(message)
    await db.commit()
    return {"message": "Message deleted", "id": message_id}

@api_router.get("/feedback", response_model=list[FeedbackRead], tags=["feedback"])
async def list_feedback(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Feedback).order_by(Feedback.id.desc()))
    return result.scalars().all()

@api_router.post("/feedback", response_model=FeedbackRead, status_code=201, tags=["feedback"])
async def create_feedback(payload: FeedbackCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.scalar(select(Feedback).where(Feedback.message_id == payload.message_id))
    if existing:
        raise HTTPException(status_code=409, detail="Feedback for this message already exists")
    feedback = Feedback(**payload.model_dump())
    db.add(feedback)
    await db.commit()
    await db.refresh(feedback)
    return feedback

@api_router.get("/feedback/{feedback_id}", response_model=FeedbackRead, tags=["feedback"])
async def get_feedback(feedback_id: int, db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Feedback, feedback_id, "Feedback")

@api_router.put("/feedback/{feedback_id}", response_model=FeedbackRead, tags=["feedback"])
async def update_feedback(feedback_id: int, payload: FeedbackCreate, db: AsyncSession = Depends(get_db)):
    feedback = await get_or_404(db, Feedback, feedback_id, "Feedback")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(feedback, field, value)
    await db.commit()
    await db.refresh(feedback)
    return feedback

@api_router.delete("/feedback/{feedback_id}", tags=["feedback"])
async def delete_feedback(feedback_id: int, db: AsyncSession = Depends(get_db)):
    feedback = await get_or_404(db, Feedback, feedback_id, "Feedback")
    await db.delete(feedback)
    await db.commit()
    return {"message": "Feedback deleted", "id": feedback_id}

@api_router.get("/tools", response_model=list[ToolRead], tags=["tools"])
async def list_tools(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Tool).order_by(Tool.id.desc()))
    return result.scalars().all()

@api_router.post("/tools", response_model=ToolRead, status_code=201, tags=["tools"])
async def create_tool(payload: ToolCreate, db: AsyncSession = Depends(get_db)):
    existing = await db.scalar(select(Tool).where(Tool.name == payload.name))
    if existing:
        raise HTTPException(status_code=409, detail="Tool name already exists")
    tool = Tool(**payload.model_dump())
    db.add(tool)
    await db.commit()
    await db.refresh(tool)
    return tool

@api_router.get("/tools/{tool_id}", response_model=ToolRead, tags=["tools"])
async def get_tool(tool_id: int, db: AsyncSession = Depends(get_db)):
    return await get_or_404(db, Tool, tool_id, "Tool")

@api_router.put("/tools/{tool_id}", response_model=ToolRead, tags=["tools"])
async def update_tool(tool_id: int, payload: ToolCreate, db: AsyncSession = Depends(get_db)):
    tool = await get_or_404(db, Tool, tool_id, "Tool")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(tool, field, value)
    await db.commit()
    await db.refresh(tool)
    return tool

@api_router.delete("/tools/{tool_id}", tags=["tools"])
async def delete_tool(tool_id: int, db: AsyncSession = Depends(get_db)):
    tool = await get_or_404(db, Tool, tool_id, "Tool")
    await db.delete(tool)
    await db.commit()
    return {"message": "Tool deleted", "id": tool_id}
