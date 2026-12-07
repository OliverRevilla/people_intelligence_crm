from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from people_crm.api.providers import router as providers_router
from people_crm.api.routes import router
from people_crm.api.search import router as search_router
from people_crm.config import settings

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Idempotency-Key"],
)
app.include_router(router)
app.include_router(providers_router)
app.include_router(search_router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "environment": settings.app_env}


@app.get("/api/v1/health", tags=["system"])
def api_health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}
