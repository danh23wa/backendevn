from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.tools.tool_registry import get_tool_registry


class ToolExecutor:
    """Executes tools with given parameters"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.registry = get_tool_registry()

    async def execute(self, tool_name: str, params: dict[str, Any]) -> Any:
        """
        Execute a tool by name with the given parameters.

        Args:
            tool_name: Name of the tool to execute
            params: Dictionary of parameters for the tool

        Returns:
            Result from the tool execution
        """
        tool_def = self.registry.get(tool_name)
        if not tool_def:
            raise ValueError(f"Tool '{tool_name}' not found in registry")

        if not tool_def.handler:
            raise ValueError(f"Tool '{tool_name}' has no handler")

        # Call the tool handler with db + params
        try:
            result = await tool_def.handler(db=self.db, **params)
            return result
        except TypeError as e:
            raise ValueError(
                f"Failed to call tool '{tool_name}' with params {params}: {e}"
            ) from e
