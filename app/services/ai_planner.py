from __future__ import annotations

import asyncio
import json
from typing import Any

from app.core.config import Settings
from app.services.ai_client import AIClient
from app.tools.tool_registry import get_tool_registry


class AIPlan:
    """Represents AI's decision on what to do"""

    def __init__(self, tool_name: str | None, params: dict[str, Any], reasoning: str):
        self.tool_name = tool_name
        self.params = params
        self.reasoning = reasoning


class AIPlannerService:
    """Uses AI to analyze a question and decide which tool to use"""

    def __init__(self, settings: Settings, ai_client: AIClient):
        self.settings = settings
        self.ai_client = ai_client
        self.registry = get_tool_registry()

    async def plan(self, question: str) -> AIPlan:
        """
        Given a natural-language question, use AI to decide which tool to call.
        Returns: AIPlan with tool_name and parameters.
        """
        # Build tool descriptions for AI
        tools_description = self._build_tools_description()

        # Get database schema for AI to use in SQL generation
        schema_info = await self._get_schema_info()

        system_prompt = f"""Bạn là AI assistant chuyên về kiểm soát chất lượng bê tông (QC).

Khi người dùng hỏi một câu hỏi, hãy:
1. Hiểu ý định của họ
2. Chọn 1 tool phù hợp từ danh sách tools HOẶC viết SQL query nếu không có tool
3. Trích xuất tham số cần thiết từ câu hỏi

Các tool có sẵn:
{tools_description}

SCHEMA DATABASE THẬT:
{schema_info}

QUAN TRỌNG KHI DÙNG SQL:
- Chỉ dùng tên cột và bảng chính xác từ schema ở trên
- Không tự đoán tên cột - dùng tên thật từ schema
- Chỉ SELECT queries - không DELETE, DROP, INSERT
- Nếu cần kết hợp dữ liệu từ nhiều bảng, dùng JOIN
- Để ngày tháng, dùng CAST hoặc DATE functions
- Decimal/Numeric fields có thể cần CAST để tính toán

Ví dụ SQL đúng:
- SELECT AVG(value) FROM test_results WHERE test_type = 'compressive_strength'
- SELECT * FROM samples WHERE concrete_grade = 'M300' AND project_id = 1
- SELECT s.*, tr.value FROM samples s JOIN test_results tr ON s.id = tr.sample_id

Trả lời dưới dạng JSON (không thêm markdown, chỉ JSON thuần):
{{
  "tool": "tên_tool_hoặc_null",
  "params": {{"param1": "value1", "query": "SELECT..."}},
  "reasoning": "giải thích ngắn tại sao chọn tool này"
}}"""

        user_prompt = f"Câu hỏi: {question}"

        response_text = await self.ai_client.chat(
            prompt=user_prompt, system_prompt=system_prompt
        )

        return self._parse_plan(response_text)

    async def _get_schema_info(self) -> str:
        """Get database schema information"""
        try:
            from app.tools.schema_reader import SchemaReader
            from app.db.database import engine
            
            schema = SchemaReader.get_schema_info(engine)
            return schema
        except Exception as e:
            return f"# Error reading schema: {str(e)}"

    def _build_tools_description(self) -> str:
        """Create a description of all available tools"""
        tools_list = self.registry.list()
        descriptions = []
        for tool in tools_list:
            desc = f"- {tool['name']}: {tool['description']}"
            if tool.get("parameters"):
                params = ", ".join(tool["parameters"].keys())
                desc += f" (params: {params})"
            descriptions.append(desc)
        return "\n".join(descriptions)

    def _parse_plan(self, response_text: str) -> AIPlan:
        """Parse JSON response from AI"""
        try:
            # Try to extract JSON from response
            import re

            json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(0)
                data = json.loads(json_str)
            else:
                data = json.loads(response_text)

            tool_name = data.get("tool")
            params = data.get("params", {})
            reasoning = data.get("reasoning", "")

            return AIPlan(tool_name=tool_name, params=params, reasoning=reasoning)
        except (json.JSONDecodeError, AttributeError) as e:
            raise ValueError(f"Failed to parse AI planner response: {response_text}") from e
