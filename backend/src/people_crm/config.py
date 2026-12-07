from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "people-intelligence-crm"
    app_env: str = "development"
    postgres_dsn: str = "postgresql+psycopg://people_crm:people_crm_dev@localhost:5432/people_crm"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "people_crm_dev"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
