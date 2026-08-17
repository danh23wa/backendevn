from __future__ import annotations

from typing import Any
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.query_history import QueryHistory


class QueryHistoryService:
    """Service for saving and retrieving AI query history"""

    @staticmethod
    async def save_query(
        db: AsyncSession,
        user_question: str,
        ai_reasoning: str,
        provider: str,
        model: str,
        tool_selected: str | None,
        tool_params: dict | None,
        sql_query: str | None,
        tool_result: Any,
        final_answer: str,
        execution_status: str = "success",
        error_message: str | None = None,
        response_time_ms: int | None = None,
    ) -> QueryHistory:
        """Save a query to history"""
        history = QueryHistory(
            user_question=user_question,
            ai_reasoning=ai_reasoning,
            provider=provider,
            model=model,
            tool_selected=tool_selected,
            tool_params=tool_params,
            sql_query=sql_query,
            tool_result=tool_result if isinstance(tool_result, (dict, list, type(None))) else str(tool_result),
            final_answer=final_answer,
            execution_status=execution_status,
            error_message=error_message,
            response_time_ms=response_time_ms,
        )
        db.add(history)
        await db.commit()
        await db.refresh(history)
        return history

    @staticmethod
    async def get_query_history(
        db: AsyncSession,
        limit: int = 100,
        tool_selected: str | None = None,
        execution_status: str | None = None,
    ) -> list[QueryHistory]:
        """Get recent query history with optional filters"""
        stmt = select(QueryHistory)

        if tool_selected:
            stmt = stmt.where(QueryHistory.tool_selected == tool_selected)
        if execution_status:
            stmt = stmt.where(QueryHistory.execution_status == execution_status)

        stmt = stmt.order_by(QueryHistory.created_at.desc()).limit(limit)
        result = await db.execute(stmt)
        return result.scalars().all()

    @staticmethod
    async def get_tool_statistics(db: AsyncSession) -> list[dict[str, Any]]:
        """Get statistics on which tools are used most frequently"""
        stmt = select(
            QueryHistory.tool_selected,
            func.count(QueryHistory.id).label("count"),
            func.sum(
                func.cast(
                    func.case(
                        (QueryHistory.execution_status == "success", 1),
                        else_=0
                    ),
                    type_=int
                )
            ).label("success_count"),
        ).group_by(QueryHistory.tool_selected).order_by(func.count(QueryHistory.id).desc())

        result = await db.execute(stmt)
        rows = result.all()

        return [
            {
                "tool": row[0] or "direct_answer",
                "total_count": row[1],
                "success_count": row[2] or 0,
                "success_rate": f"{((row[2] or 0) / row[1] * 100):.1f}%" if row[1] > 0 else "0%",
            }
            for row in rows
        ]

    @staticmethod
    async def get_popular_questions(
        db: AsyncSession,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Get most frequently asked questions"""
        stmt = select(
            QueryHistory.user_question,
            func.count(QueryHistory.id).label("count"),
            func.max(QueryHistory.created_at).label("last_asked"),
        ).group_by(QueryHistory.user_question).order_by(func.count(QueryHistory.id).desc()).limit(limit)

        result = await db.execute(stmt)
        rows = result.all()

        return [
            {
                "question": row[0],
                "count": row[1],
                "last_asked": row[2].isoformat() if row[2] else None,
            }
            for row in rows
        ]

    @staticmethod
    async def get_error_statistics(db: AsyncSession) -> dict[str, Any]:
        """Get statistics on errors"""
        total = await db.scalar(select(func.count()).select_from(QueryHistory))
        errors = await db.scalar(
            select(func.count()).select_from(QueryHistory).where(QueryHistory.execution_status == "error")
        )

        return {
            "total_queries": total or 0,
            "error_count": errors or 0,
            "error_rate": f"{((errors or 0) / (total or 1) * 100):.1f}%",
        }
