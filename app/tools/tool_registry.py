from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class ToolDefinition:
    name: str
    description: str
    parameters: dict[str, Any] = field(default_factory=dict)
    handler: Callable[..., Any] | None = None


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolDefinition | None:
        return self._tools.get(name)

    def list(self) -> list[dict[str, Any]]:
        return [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.parameters,
            }
            for tool in self._tools.values()
        ]

    def names(self) -> list[str]:
        return list(self._tools.keys())


def get_tool_registry() -> ToolRegistry:
    from app.tools.business_tools import (
        find_concrete_batches,
        find_documents_for_project,
        find_missing_28d_results,
        find_projects,
        find_samples,
        find_test_results,
        get_project_summary,
    )
    from app.tools.sql_query_tool import execute_sql_query

    registry = ToolRegistry()
    registry.register(
        ToolDefinition(
            name="find_projects",
            description="Find project records by code, id, or name.",
            parameters={
                "project_id": {"type": "integer", "required": False},
                "code": {"type": "string", "required": False},
                "name": {"type": "string", "required": False},
            },
            handler=find_projects,
        )
    )
    registry.register(
        ToolDefinition(
            name="find_samples",
            description="Search concrete samples by project, grade, batch code, sample type, or casting date.",
            parameters={
                "project_id": {"type": "integer", "required": False},
                "concrete_grade": {"type": "string", "required": False},
                "batch_code": {"type": "string", "required": False},
                "sample_type": {"type": "string", "required": False},
                "casting_date": {"type": "string", "required": False},
            },
            handler=find_samples,
        )
    )
    registry.register(
        ToolDefinition(
            name="find_test_results",
            description="Search concrete test results by sample, type, age, or status.",
            parameters={
                "sample_id": {"type": "integer", "required": False},
                "test_type": {"type": "string", "required": False},
                "result_status": {"type": "string", "required": False},
                "age_days": {"type": "integer", "required": False},
            },
            handler=find_test_results,
        )
    )
    registry.register(
        ToolDefinition(
            name="find_concrete_batches",
            description="Find concrete batches by project, status, batch code, or grade.",
            parameters={
                "project_id": {"type": "integer", "required": False},
                "concrete_grade": {"type": "string", "required": False},
                "status": {"type": "string", "required": False},
                "batch_code": {"type": "string", "required": False},
            },
            handler=find_concrete_batches,
        )
    )
    registry.register(
        ToolDefinition(
            name="get_project_summary",
            description="Return a summary of key counts for a specific project.",
            parameters={
                "project_id": {"type": "integer", "required": True},
            },
            handler=get_project_summary,
        )
    )
    registry.register(
        ToolDefinition(
            name="find_missing_28d_results",
            description="List samples that are missing 28-day strength results.",
            parameters={
                "project_id": {"type": "integer", "required": False},
            },
            handler=find_missing_28d_results,
        )
    )
    registry.register(
        ToolDefinition(
            name="find_documents_for_project",
            description="List project documents and files associated with a project.",
            parameters={
                "project_id": {"type": "integer", "required": True},
            },
            handler=find_documents_for_project,
        )
    )
    registry.register(
        ToolDefinition(
            name="execute_sql_query",
            description="Execute a custom SQL SELECT query to answer complex questions. Use this when other tools don't fit. Query is validated for safety (only SELECT allowed).",
            parameters={
                "query": {
                    "type": "string",
                    "required": True,
                    "description": "SQL SELECT query (only SELECT queries allowed for security)",
                },
                "description": {
                    "type": "string",
                    "required": False,
                    "description": "What this query is trying to find",
                },
            },
            handler=execute_sql_query,
        )
    )
    return registry
