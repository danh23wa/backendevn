# Concrete AI Backend

Backend Python + FastAPI + MySQL cho hệ thống quản lý dự án bê tông và AI.

## Bảng chính

- projects
- documents
- samples
- test_results
- concrete_batches
- conversations
- messages
- feedback
- tools

## Quan hệ

projects
├── documents
├── samples
│   └── test_results
├── concrete_batches
└── conversations
    └── messages
        └── feedback

tools độc lập, dùng để lưu các tool/logic đã được đánh giá là đúng và có thể tái sử dụng.

## Chạy bằng Docker

```bash
docker compose up --build
```

API: http://localhost:8000
Swagger: http://localhost:8000/docs

## Chạy local

1. Tạo MySQL database `concrete_ai`.
2. Copy `.env.example` thành `.env`.
3. Cài package:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

4. Chạy:

```bash
uvicorn app.main:app --reload
```

Ở DEBUG, schema được tạo tự động. Khi triển khai thật nên dùng Alembic:

```bash
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

## Gợi ý mở rộng AI

`feedback` được thiết kế để lưu:
- câu trả lời đúng/sai
- nhận xét
- câu trả lời/kiến thức đã sửa

`tools` có thể lưu schema + implementation + version để sau này biến những mẫu xử lý đã được xác nhận là đúng thành tool tái sử dụng.
