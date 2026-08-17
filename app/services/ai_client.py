from __future__ import annotations

import asyncio
import json
import urllib.parse
import urllib.request
import urllib.error
from typing import Any

from app.core.config import Settings


class AIClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        provider = (settings.ai_provider or "").lower()
        if provider in {"openai", "azure", "openrouter", "gemini"} and not settings.ai_api_key:
            raise ValueError("AI_API_KEY is not configured. Add it to your .env file.")

    async def chat(self, prompt: str, system_prompt: str | None = None) -> str:
        """Make an async call to the AI API using the built-in urllib library."""
        provider = (self.settings.ai_provider or "").lower()

        if provider == "gemini":
            return await self._chat_gemini(prompt, system_prompt)
        else:
            # OpenAI-compatible (openai, azure, openrouter)
            return await self._chat_openai(prompt, system_prompt)

    async def _chat_openai(self, prompt: str, system_prompt: str | None = None) -> str:
        """OpenAI-compatible API format."""
        url = f"{self.settings.ai_base_url.rstrip('/')}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.settings.ai_api_key:
            headers["Authorization"] = f"Bearer {self.settings.ai_api_key}"

        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self.settings.ai_model,
            "messages": messages,
            "temperature": 0.2,
        }

        loop = asyncio.get_event_loop()
        response_text = await loop.run_in_executor(
            None,
            self._make_request,
            url,
            headers,
            json.dumps(payload),
        )
        body = json.loads(response_text)

        if not body.get("choices"):
            raise ValueError("AI response is empty or malformed.")

        content = body["choices"][0]["message"]["content"]
        if isinstance(content, list):
            return "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
        return str(content)

    async def _chat_gemini(self, prompt: str, system_prompt: str | None = None) -> str:
        """Google Gemini API format."""
        # Gemini API: https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent
        base_url = self.settings.ai_base_url.rstrip("/")
        model = self.settings.ai_model
        api_key = self.settings.ai_api_key

        url = f"{base_url}/models/{model}:generateContent?key={urllib.parse.quote(api_key)}"
        headers = {"Content-Type": "application/json"}

        # Gemini uses different format: contents with parts
        contents = []
        if system_prompt:
            contents.append({
                "role": "user",
                "parts": [{"text": system_prompt}]
            })
            contents.append({
                "role": "model",
                "parts": [{"text": "Understood, I will follow these instructions."}]
            })

        contents.append({
            "role": "user",
            "parts": [{"text": prompt}]
        })

        payload: dict[str, Any] = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.2,
            },
        }

        loop = asyncio.get_event_loop()
        response_text = await loop.run_in_executor(
            None,
            self._make_request,
            url,
            headers,
            json.dumps(payload),
        )
        body = json.loads(response_text)

        if not body.get("candidates"):
            raise ValueError("Gemini response is empty or malformed.")

        content = body["candidates"][0]["content"]["parts"][0].get("text", "")
        return str(content)

    def _make_request(self, url: str, headers: dict[str, str], data: str) -> str:
        """Synchronous HTTP request using urllib (called in executor for async context)."""
        req = urllib.request.Request(url, data=data.encode("utf-8"), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.settings.ai_timeout_seconds) as response:
                return response.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8")
            raise ValueError(f"HTTP {e.code}: {error_body}") from e
        except urllib.error.URLError as e:
            raise ValueError(f"Connection error: {e.reason}") from e
