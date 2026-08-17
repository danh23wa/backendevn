#!/usr/bin/env python3
"""
Test script for AI endpoint
Run: python test_ai.py
"""

import asyncio
import sys
from pathlib import Path

# Add workspace to path
sys.path.insert(0, str(Path(__file__).parent))

from app.core.config import settings
from app.services.ai_client import AIClient


async def main():
    print("=" * 60)
    print("🤖 AI Backend Test")
    print("=" * 60)
    print(f"\nProvider: {settings.ai_provider}")
    print(f"Model: {settings.ai_model}")
    print(f"Base URL: {settings.ai_base_url}")
    print(f"API Key configured: {'✓' if settings.ai_api_key and settings.ai_api_key != 'your_openai_api_key_here' else '✗ (placeholder)'}")
    
    if settings.ai_api_key == "your_openai_api_key_here":
        print("\n❌ ERROR: API key is still a placeholder.")
        print("   Please update AI_API_KEY in .env with your real OpenAI API key.")
        print("   You can get one at: https://platform.openai.com/api-keys")
        return
    
    try:
        client = AIClient(settings)
        
        # Test 1: Simple greeting
        print("\n" + "=" * 60)
        print("Test 1: Simple greeting")
        print("=" * 60)
        prompt = "Xin chào! Hãy giới thiệu bản thân ngắn gọn."
        print(f"\nPrompt: {prompt}")
        print("\nResponse:")
        response = await client.chat(prompt=prompt)
        print(response)
        
        # Test 2: Business context
        print("\n" + "=" * 60)
        print("Test 2: Business context (Concrete QC)")
        print("=" * 60)
        prompt = "Hãy giải thích ngắn gọn tại sao cần kiểm tra sức nén bê tông ở 28 ngày?"
        system = "Bạn là chuyên gia về kiểm soát chất lượng bê tông (QC) trong xây dựng."
        print(f"\nPrompt: {prompt}")
        print(f"System: {system}")
        print("\nResponse:")
        response = await client.chat(prompt=prompt, system_prompt=system)
        print(response)
        
        print("\n" + "=" * 60)
        print("✅ All tests passed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
