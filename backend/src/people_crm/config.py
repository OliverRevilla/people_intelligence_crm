from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "people-intelligence-crm"
    app_env: str = "development"
    postgres_dsn: str = "postgresql+psycopg://people_crm:people_crm_dev@localhost:5432/people_crm"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "people_crm_dev"
    redis_url: str = "redis://localhost:6379/0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,https://localhost,http://localhost"
    brave_search_api_key: str | None = None
    x_api_bearer_token: str | None = None
    reddit_client_id: str | None = None
    reddit_client_secret: str | None = None
    reddit_user_agent: str = "people-intelligence-crm/0.1 by local-user"
    search_timeout_seconds: float = Field(default=8.0, gt=0, le=30)
    auth_username: str | None = None
    auth_password_hash: str | None = None
    auth_session_idle_seconds: int = Field(default=1800, ge=60, le=86400)
    auth_session_absolute_seconds: int = Field(default=28800, ge=300, le=604800)
    auth_cookie_secure: bool = False
    research_jobs_path: str = ".data/research_jobs.json"
    research_simulated_steps: int = Field(default=3, ge=1, le=100)
    research_simulated_delay_seconds: float = Field(default=0.01, ge=0, le=10)

    model_config = SettingsConfigDict(
        env_file=(
            REPOSITORY_ROOT / ".env",
            BACKEND_ROOT / ".env",
            REPOSITORY_ROOT / ".env.local",
            BACKEND_ROOT / ".env.local",
        ),
        extra="ignore",
    )


settings = Settings()


def cors_origin_list() -> list[str]:
    return [origin.strip() for origin in settings.cors_origins.split(",") if origin.strip()]
