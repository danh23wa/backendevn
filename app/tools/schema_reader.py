from __future__ import annotations

from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncEngine


class SchemaReader:
    """Reads database schema information for AI to use when generating SQL"""

    @staticmethod
    def get_schema_info(engine: AsyncEngine) -> str:
        """
        Get schema information in a format AI can understand.
        Returns a formatted string describing all tables and their columns.
        """
        # Get sync inspector from the engine's sync engine
        inspector = inspect(engine.sync_engine)
        
        schema_lines = ["# Database Schema\n"]
        
        for table_name in sorted(inspector.get_table_names()):
            if table_name.startswith("sqlite_"):
                continue
                
            schema_lines.append(f"\n## Table: {table_name}")
            columns = inspector.get_columns(table_name)
            
            for col in columns:
                col_name = col["name"]
                col_type = str(col["type"])
                nullable = "nullable" if col["nullable"] else "NOT NULL"
                schema_lines.append(f"  - {col_name}: {col_type} ({nullable})")
        
        return "\n".join(schema_lines)


async def get_database_schema(db) -> str:
    """Tool for AI to understand database schema"""
    from app.db.database import engine
    schema = SchemaReader.get_schema_info(engine)
    return schema
