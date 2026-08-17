#!/usr/bin/env python3
"""
Demo: AI Tool Calling with SQL Generation
Demonstrates AI reading real schema and generating correct SQL
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.core.config import settings
from app.services.ai_client import AIClient
from app.services.ai_planner import AIPlannerService
from app.tools.schema_reader import SchemaReader
from app.db.database import engine
from app.tools.tool_registry import get_tool_registry


async def main():
    print("=" * 80)
    print("🤖 AI Tool Calling with Real Schema Demo")
    print("=" * 80)

    ai_client = AIClient(settings)
    planner = AIPlannerService(settings, ai_client)
    registry = get_tool_registry()

    print(f"\n✅ Using: {settings.ai_provider} / {settings.ai_model}")
    print(f"✅ Available tools: {len(registry.list())}")

    # Show schema
    print("\n" + "=" * 80)
    print("📋 Database Schema (provided to AI):")
    print("=" * 80)
    schema = SchemaReader.get_schema_info(engine)
    print(schema)

    # Test questions
    test_questions = [
        "Tìm tất cả dự án",
        "Dự án nào có mã P001?",
        "Trung bình cường độ nén 28 ngày của bê tông M300 là bao nhiêu?",
        "Danh sách các mẫu bê tông M300 cần kiểm tra 28 ngày",
    ]

    print("\n" + "=" * 80)
    print("🧪 Test Questions & AI Planning:")
    print("=" * 80)

    for i, question in enumerate(test_questions, 1):
        print(f"\n{i}. Question: {question}")
        print("-" * 80)

        try:
            plan = await planner.plan(question)
            print(f"   AI Reasoning: {plan.reasoning}")
            print(f"   Selected Tool: {plan.tool_name}")
            if plan.params:
                print(f"   Parameters:")
                for key, value in plan.params.items():
                    if key == "query":
                        print(f"     - {key}:")
                        for line in value.split("\n"):
                            print(f"       {line}")
                    else:
                        print(f"     - {key}: {value}")
        except Exception as e:
            print(f"   ❌ Error: {str(e)[:200]}")

    print("\n" + "=" * 80)
    print("✅ Demo complete!")
    print("=" * 80)
    print("\n📡 To test with database execution:")
    print("   1. Make sure MySQL is running")
    print("   2. Run: uvicorn app.main:app --reload")
    print("   3. Visit: http://localhost:8000/docs")
    print("   4. Try: POST /api/v1/ai/query-with-tools")
    print("   5. Example prompt: 'Trung bình cường độ nén 28 ngày là bao nhiêu?'")


if __name__ == "__main__":
    asyncio.run(main())
