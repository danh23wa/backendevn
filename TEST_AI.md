# Test AI Endpoint

## Quick Start

### 1️⃣ Get OpenAI API Key

1. Go to: https://platform.openai.com/api-keys
2. Login with your OpenAI account
3. Create a new API key
4. Copy the key

### 2️⃣ Update .env

Replace `your_openai_api_key_here` in `.env` with your actual key:

```
AI_API_KEY=sk-proj-xxxxxxxxx...
```

### 3️⃣ Test with Python Script

```bash
cd /Users/danh/Desktop/concrete_ai_backend
. .venv/bin/activate
python test_ai.py
```

Output should show:
```
============================================================
🤖 AI Backend Test
============================================================

Provider: openai
Model: gpt-4o-mini
Base URL: https://api.openai.com/v1
API Key configured: ✓
...
✅ All tests passed!
```

---

## Alternative: Test via API Server

### Start Server

```bash
cd /Users/danh/Desktop/concrete_ai_backend
. .venv/bin/activate
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Server runs at: http://localhost:8000

### Via Swagger UI

Visit: http://localhost:8000/docs

Click on: `POST /api/v1/ai/query`

Click "Try it out"

Paste this in the request body:
```json
{
  "prompt": "Bê tông M300 là gì?"
}
```

Click "Execute"

### Via cURL

```bash
curl -X POST "http://localhost:8000/api/v1/ai/query" \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Bê tông M300 là gì?"}'
```

### Via Python requests

```python
import requests
import json

response = requests.post(
    "http://localhost:8000/api/v1/ai/query",
    headers={"Content-Type": "application/json"},
    json={"prompt": "Bê tông M300 là gì?"}
)
print(json.dumps(response.json(), indent=2, ensure_ascii=False))
```

---

## Example Requests

### Request 1: Simple Question
```json
{
  "prompt": "Bê tông M300 là bê tông loại gì?"
}
```

### Request 2: With System Prompt
```json
{
  "prompt": "Hãy giải thích bê tông M300",
  "system_prompt": "Bạn là chuyên gia kiểm soát chất lượng bê tông (QC). Trả lời ngắn gọn, chuyên nghiệp."
}
```

### Request 3: Business Context
```json
{
  "prompt": "Tại sao phải kiểm tra 28 ngày sức nén bê tông?",
  "system_prompt": "Bạn là kỹ sư QC bê tông. Giải thích chi tiết nhưng không quá dài."
}
```

---

## Troubleshooting

### ❌ "AI_API_KEY is not configured"
- Update `.env` with real API key
- Restart server

### ❌ "Unauthorized" (401)
- API key is invalid or expired
- Generate new key at https://platform.openai.com/api-keys

### ❌ "Connection refused"
- Server not running
- Run: `uvicorn app.main:app --reload`

### ❌ "Request timeout"
- API response too slow (default 30s timeout)
- Check internet connection
- Retry
