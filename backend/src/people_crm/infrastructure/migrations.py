from pathlib import Path

from sqlalchemy import create_engine, text


def apply_sql_migrations(database_url: str, migrations_dir: str | Path) -> None:
    """Apply the checked-in SQL migrations transactionally for local/MVP deployments."""
    engine = create_engine(database_url, pool_pre_ping=True)
    migration_dir = Path(migrations_dir)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations (version VARCHAR(120) PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"))
        applied = {row[0] for row in connection.execute(text("SELECT version FROM schema_migrations"))}
        for path in sorted(migration_dir.glob("*.sql")):
            if path.name in applied:
                continue
            connection.exec_driver_sql(path.read_text(encoding="utf-8"))
            connection.execute(text("INSERT INTO schema_migrations(version) VALUES (:version)"), {"version": path.name})
