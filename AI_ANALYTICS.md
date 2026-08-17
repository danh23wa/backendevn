# 📊 AI Query Analytics & History System

## Overview

Hệ thống tự động ghi lại mỗi query mà người dùng hỏi, từ đó bạn có thể:
- Xem lịch sử chi tiết
- Phân tích tool nào được dùng nhiều nhất
- Tìm câu hỏi lặp lại
- Xác định lỗi thường gặp
- **Quyết định nên tạo business tool nào tiếp theo**

---

## 📋 Dữ liệu được lưu

Mỗi query được lưu với thông tin chi tiết:

```
id                      → Unique ID
user_question           → Câu hỏi gốc
ai_reasoning            → Tư duy của AI
provider                → gemini / openai
model                   → gemini-3.5-flash
tool_selected           → find_projects / execute_sql_query / null
tool_params             → Parameters của tool: {"code": "P001"}
sql_query               → SQL query nếu AI tự sinh
tool_result             → Kết quả từ tool/query
final_answer            → Câu trả lời cuối cùng
execution_status        → success / error
error_message           → Chi tiết lỗi (nếu có)
response_time_ms        → Thời gian xử lý (ms)
created_at              → Thời gian tạo query
```

---

## 🚀 API Endpoints

### 1. Xem lịch sử
```bash
GET /api/v1/ai/history?limit=100&tool=execute_sql_query&status=success
```

Response:
```json
{
  "ok": true,
  "total": 5,
  "queries": [
    {
      "id": 1,
      "question": "Trung bình cường độ M300 28 ngày?",
      "tool": "execute_sql_query",
      "status": "success",
      "response_time_ms": 1250,
      "created_at": "2026-08-17T10:30:45"
    }
  ]
}
```

---

### 2. Thống kê tool usage
```bash
GET /api/v1/ai/stats/tools
```

Response:
```json
{
  "ok": true,
  "total_tools": 8,
  "tools": [
    {
      "tool": "execute_sql_query",
      "total_count": 45,
      "success_count": 42,
      "success_rate": "93.3%"
    },
    {
      "tool": "find_projects",
      "total_count": 32,
      "success_count": 32,
      "success_rate": "100.0%"
    }
  ]
}
```

---

### 3. Câu hỏi phổ biến
```bash
GET /api/v1/ai/stats/popular-questions?limit=20
```

Response:
```json
{
  "ok": true,
  "total": 3,
  "questions": [
    {
      "question": "Cường độ M300 28 ngày là bao nhiêu?",
      "count": 12,
      "last_asked": "2026-08-17T14:22:10"
    },
    {
      "question": "Những mẫu nào thiếu 28 ngày?",
      "count": 8,
      "last_asked": "2026-08-17T13:15:45"
    }
  ]
}
```

---

### 4. Thống kê lỗi
```bash
GET /api/v1/ai/stats/errors
```

Response:
```json
{
  "ok": true,
  "stats": {
    "total_queries": 87,
    "error_count": 3,
    "error_rate": "3.4%"
  }
}
```

---

## 💡 Cách sử dụng Analytics để phát triển

### Workflow: Quan sát → Phân tích → Tạo Tool

#### Tuần 1-2: Thu thập dữ liệu
```bash
# Người dùng hỏi các câu hỏi
# Mỗi câu được lưu tự động
```

#### Tuần 3: Phân tích
```bash
# Xem câu hỏi phổ biến
curl http://localhost:8000/api/v1/ai/stats/popular-questions

# Nếu thấy "Cường độ M300 28 ngày?" hỏi 12 lần
# → Nên tạo tool get_concrete_quality_stats
```

#### Tuần 4+: Tạo Business Tool
```python
async def get_concrete_quality_stats(
    db: AsyncSession,
    concrete_grade: str,
    age_days: int = 28,
    project_id: int | None = None
) -> dict:
    """Query thống kê cường độ"""
    ...
```

Thêm vào registry:
```python
registry.register(
    ToolDefinition(
        name="get_concrete_quality_stats",
        description="...",
        handler=get_concrete_quality_stats
    )
)
```

#### Kết quả:
- Lần sau hỏi "Cường độ M300 28 ngày?" → AI dùng tool mới
- Không cần tạo SQL → nhanh hơn, chính xác hơn

---

## 📊 Ví dụ Decision Tree

```
Tổng queries: 100

Tool usage:
┌─ execute_sql_query:  45 (45%)
│  └─ success: 42 (93.3%)
│     → Nên tạo tool cho SQL patterns lặp lại
│
├─ find_projects:      32 (32%)
│  └─ success: 32 (100%)
│     → Hoạt động tốt, không cần sửa
│
├─ find_samples:       15 (15%)
│  └─ success: 12 (80%)
│     → Có lỗi, kiểm tra logic
│
└─ find_test_results:   8 (8%)
   └─ success: 8 (100%)
      → Hoạt động tốt
```

---

## 🎯 Metrics để xác định nên tạo tool

| Tần suất | Hành động |
|---------|----------|
| > 100 lần | ✅ Ưu tiên tạo tool |
| 50-100 lần | ⚠️ Xem xét tạo tool |
| 10-50 lần | 🤔 Monitor, chưa tạo |
| < 10 lần | ❌ Giữ SQL động |

---

## 🔍 Query History Detail

Xem chi tiết một query:

```bash
GET /api/v1/ai/history/1
```

Response:
```json
{
  "id": 1,
  "user_question": "Trung bình cường độ M300 28 ngày?",
  "ai_reasoning": "Câu hỏi yêu cầu tính toán thống kê...",
  "provider": "gemini",
  "model": "gemini-3.5-flash",
  "tool_selected": "execute_sql_query",
  "tool_params": {
    "query": "SELECT AVG(value) FROM test_results WHERE..."
  },
  "sql_query": "SELECT AVG(value) FROM test_results...",
  "tool_result": [{"avg_value": 34.5}],
  "final_answer": "Trung bình cường độ M300 28 ngày là 34.5 MPa",
  "execution_status": "success",
  "response_time_ms": 1250,
  "created_at": "2026-08-17T10:30:45"
}
```

---

## 📈 Insights bạn có thể lấy

1. **Pattern Analysis**
   - "Tất cả câu hỏi về M300 đều hỏi cường độ 28 ngày"
   - → Tạo tool `get_grade_strength_stats`

2. **Error Analysis**
   - "3 lần execute_sql_query bị lỗi unknown column"
   - → AI đang đoán sai tên cột
   - → Cập nhật schema reader

3. **Performance**
   - "SQL queries trung bình 800ms, tools trung bình 200ms"
   - → Ưu tiên tạo tool cho câu hỏi hay hỏi

4. **User Behavior**
   - "Mỗi ngày có ~10 câu về M300, ~5 câu về M400"
   - → Tạo tools cho 2 grade phổ biến nhất

---

## 🚀 Next Steps

1. ✅ Query History model + service
2. ✅ Auto-save mỗi query
3. ✅ 4 analytics endpoints
4. 📋 (Tùy chọn) Admin dashboard UI
5. 📋 (Tùy chọn) Email alerts khi có pattern mới

---

**Mục tiêu:** Hệ thống tự học từ lịch sử để cải thiện dần theo thời gian.
