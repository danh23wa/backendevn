from fastapi import FastAPI
from app.core.config import settings
from app.db.database import engine, Base
from app.api.router import api_router

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    debug=settings.debug,
)

app.include_router(api_router, prefix=settings.api_prefix)

@app.get("/health")
async def health():
    return {"status": "ok", "database": "mysql"}

@app.on_event("startup")
async def startup():
    # Development convenience. Use Alembic in production.
    if settings.debug:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

@app.on_event("shutdown")
async def shutdown():
    await engine.dispose()
