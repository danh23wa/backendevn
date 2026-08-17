#!/usr/bin/env python3
"""
Demo: AI Tool Calling
Demonstrates how AI chooses and executes tools based on questions
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.core.config import settings
from app.services.ai_client import AIClient
from app.services.ai_planner import AIPlannerService
from app.tools.tool_registry import get_tool_registry


async def main():
    print("=" * 70)
    print("🤖 AI Tool Calling Demo")
    print("=" * 70)

    ai_client = AIClient(settings)
    planner = AIPlannerService(settings, ai_client)
    registry = get_tool_registry()

    print(f"\n✅ Using: {settings.ai_provider} / {settings.ai_model}")
    print(f"✅ Available tools: {len(registry.list())}")
    print()

    test_questions = [
        "Tìm tất cả dự án",
        "Dự án nào có mã là P001?",
        "Những mẫu bê tông M300 ở dự án 1 có ngày casting nào?",
        "Danh sách các mẫu thiếu kết quả 28 ngày",
    ]

    for i, question in enumerate(test_questions, 1):
        print(f"\n{i}. Question: {question}")
        print("-" * 70)

        try:
            plan = await planner.plan(question)
            print(f"   AI Reasoning: {plan.reasoning}")
            print(f"   Selected Tool: {plan.tool_name}")
            if plan.params:
                print(f"   Parameters: {plan.params}")
        except Exception as e:
            print(f"   ❌ Error: {str(e)[:150]}")

    print("\n" + "=" * 70)
    print("✅ Demo complete!")
    print("=" * 70)
    print("\n📡 To test with database execution:")
    print("   1. Run: uvicorn app.main:app --reload")
    print("   2. Visit: http://localhost:8000/docs")
    print("   3. Try: POST /api/v1/ai/query-with-tools")


if __name__ == "__main__":
    asyncio.run(main())
