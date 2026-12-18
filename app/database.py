"""SQLAlchemy engine, session factory, table creation and the database health check."""
import logging
import time
from dataclasses import dataclass
from typing import Optional

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

log = logging.getLogger("linguamind.database")

Base = declarative_base()

engine = None
SessionLocal = None

if settings.database_url:
    # Small pool for the free tiers. pool_pre_ping + pool_recycle survive Neon auto-suspend.
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=3,
        max_overflow=2,
        pool_recycle=240,
        connect_args={"connect_timeout": 15},
    )
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@dataclass
class DbStatus:
    ok: bool
    latency_ms: Optional[float]
    detail: str


def check_db() -> DbStatus:
    """Run SELECT 1 and measure the time. Never raises."""
    if engine is None:
        return DbStatus(False, None, "DATABASE_URL is not set")
    started = time.perf_counter()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        elapsed = (time.perf_counter() - started) * 1000
        return DbStatus(True, round(elapsed, 1), "connected")
    except Exception as exc:  # noqa: BLE001 - health check must never crash
        log.error("Database check failed: %s", exc)
        # Only the error type is shown to visitors; the full message stays in the logs.
        return DbStatus(False, None, type(exc).__name__)


def _default_sql(column) -> str:
    """SQL DEFAULT clause for simple Python-side scalar defaults (used by ensure_columns)."""
    default = column.default
    if default is None or not getattr(default, "is_scalar", False):
        return ""
    value = default.arg
    if isinstance(value, bool):
        return " DEFAULT TRUE" if value else " DEFAULT FALSE"
    if isinstance(value, (int, float)):
        return f" DEFAULT {value}"
    if isinstance(value, str):
        return " DEFAULT '" + value.replace("'", "''") + "'"
    return ""


def ensure_columns():
    """Add columns that were added to a model after its table already existed.

    create_all() never alters existing tables. This tiny helper keeps later phases
    safe without a migration tool. Table and column names come from our own models.
    """
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    for table in Base.metadata.sorted_tables:
        if table.name not in existing_tables:
            continue
        have = {col["name"] for col in inspector.get_columns(table.name)}
        for column in table.columns:
            if column.name in have:
                continue
            column_type = column.type.compile(dialect=engine.dialect)
            statement = (
                f'ALTER TABLE "{table.name}" ADD COLUMN IF NOT EXISTS '
                f'"{column.name}" {column_type}{_default_sql(column)}'
            )
            with engine.begin() as conn:
                conn.execute(text(statement))
            log.info("Added missing column %s.%s", table.name, column.name)


def init_db():
    """Create all tables that do not exist yet (safe to run on every startup)."""
    if engine is None:
        raise RuntimeError("DATABASE_URL is not set")
    import app.models  # noqa: F401  (importing registers every table on Base)

    Base.metadata.create_all(bind=engine)
    ensure_columns()


def get_db():
    """FastAPI dependency: one session per request, always closed."""
    if SessionLocal is None:
        raise RuntimeError("Database is not configured")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
