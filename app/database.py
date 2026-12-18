"""SQLAlchemy engine, session factory and the database health check."""
import logging
import time
from dataclasses import dataclass
from typing import Optional

from sqlalchemy import create_engine, text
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


def init_db():
    """Create all tables that do not exist yet (safe to run on every startup)."""
    if engine is None:
        raise RuntimeError("DATABASE_URL is not set")
    import app.models  # noqa: F401  (importing registers every table on Base)

    Base.metadata.create_all(bind=engine)


def get_db():
    """FastAPI dependency: one session per request, always closed."""
    if SessionLocal is None:
        raise RuntimeError("Database is not configured")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
