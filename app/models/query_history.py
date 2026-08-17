from datetime import datetime
from decimal import Decimal
from sqlalchemy import String, Text, DateTime, Integer, JSON, func
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base


class QueryHistory(Base):
    """Records all AI queries for analysis and tool development"""

    __tablename__ = "query_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    
    # Question & Context
    user_question: Mapped[str] = mapped_column(Text, index=True)
    
    # AI Decision
    ai_reasoning: Mapped[str] = mapped_column(Text)
    provider: Mapped[str] = mapped_column(String(50), default="gemini", index=True)
    model: Mapped[str] = mapped_column(String(100))
    
    # Tool Selection
    tool_selected: Mapped[str | None] = mapped_column(String(100), index=True, nullable=True)
    tool_params: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    
    # SQL Query (if generated)
    sql_query: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Execution Result
    tool_result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    final_answer: Mapped[str] = mapped_column(Text)
    
    # Status & Error Handling
    execution_status: Mapped[str] = mapped_column(String(50), default="success", index=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Performance
    response_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
