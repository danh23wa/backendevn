from __future__ import annotations

import re
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class SQLValidator:
    """Validates SQL queries for safety - prevents dangerous operations"""

    DANGEROUS_PATTERNS = [
        r"\bDROP\b",
        r"\bDELETE\b",
        r"\bTRUNCATE\b",
        r"\bINSERT\b",
        r"\bUPDATE\b",
        r"\bALTER\b",
        r"\bCREATE\b",
        r"\bGRANT\b",
        r"\bREVOKE\b",
    ]

    @staticmethod
    def is_safe(query: str) -> tuple[bool, str]:
        """
        Check if SQL query is safe to execute.
        Returns: (is_safe, error_message)
        """
        query_upper = query.strip().upper()

        # Must start with SELECT
        if not query_upper.startswith("SELECT"):
            return False, "Only SELECT queries are allowed for safety"

        # Check for dangerous patterns
        for pattern in SQLValidator.DANGEROUS_PATTERNS:
            if re.search(pattern, query_upper):
                return False, f"Query contains dangerous operation: {pattern.strip(r'\\b')}"

        return True, ""


async def execute_sql_query(
    db: AsyncSession,
    query: str,
    description: str = "",
) -> list[dict[str, Any]]:
    """
    Execute a SQL query safely.

    Args:
        db: AsyncSession for database access
        query: SQL query string (must be SELECT only)
        description: Description of what the query does

    Returns:
        List of row dictionaries

    Raises:
        ValueError: If query is unsafe or invalid
    """
    # Validate query
    is_safe, error_msg = SQLValidator.is_safe(query)
    if not is_safe:
        raise ValueError(f"Query blocked for safety: {error_msg}")

    try:
        # Execute query
        result = await db.execute(text(query))
        rows = result.fetchall()

        # Convert to list of dicts
        if rows:
            columns = result.keys()
            return [dict(zip(columns, row)) for row in rows]
        return []

    except Exception as e:
        raise ValueError(f"Query execution failed: {str(e)}") from e
