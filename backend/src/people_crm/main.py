from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from people_crm.api.auth import router as auth_router
from people_crm.api.exploration import router as exploration_router
from people_crm.api.graph import router as graph_router
from people_crm.api.profiles import router as profiles_router
from people_crm.api.providers import router as providers_router
from people_crm.api.research import router as research_router
from people_crm.api.routes import router
from people_crm.api.search import router as search_router
from people_crm.config import cors_origin_list, settings

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origin_list(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key", "X-CSRF-Token"],
)
app.include_router(auth_router)
app.include_router(exploration_router)
app.include_router(router)
app.include_router(providers_router)
app.include_router(profiles_router)
app.include_router(search_router)
app.include_router(research_router)
app.include_router(graph_router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    return {"status": "ok", "environment": settings.app_env}


@app.get("/api/v1/health", tags=["system"])
def api_health() -> dict[str, str]:
    return {"status": "ok", "service": settings.app_name}
