"""Central settings. Every secret comes from environment variables, never from code."""
import logging
import os
import secrets
from dataclasses import dataclass

# Log to stdout so Render shows clear startup messages in the Logs tab.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
log = logging.getLogger("linguamind.config")

APP_NAME = "LinguaMind"
APP_VERSION = "0.6.0"


def _clean(value):
    """Trim spaces and accidental quotes that people paste into dashboards."""
    return (value or "").strip().strip('"').strip("'").strip()


def _normalize_db_url(raw):
    """Neon gives postgresql://...; SQLAlchemy needs the psycopg2 driver name."""
    url = _clean(raw)
    if not url:
        return ""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url[len(prefix):]
    return url


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_version: str
    env: str
    database_url: str
    secret_key: str
    retrain_token: str
    admin_email: str
    admin_password: str
    admin_name: str


def load_settings():
    secret_key = _clean(os.getenv("SECRET_KEY"))
    if not secret_key:
        # Temporary key so the app still starts; sessions would reset on every restart.
        secret_key = secrets.token_hex(32)
        log.warning("SECRET_KEY is not set - using a temporary random key. Set it in Render.")

    database_url = _normalize_db_url(os.getenv("DATABASE_URL"))
    if not database_url:
        log.warning("DATABASE_URL is not set - the app will run without a database.")

    return Settings(
        app_name=APP_NAME,
        app_version=APP_VERSION,
        env=_clean(os.getenv("APP_ENV")) or "development",
        database_url=database_url,
        secret_key=secret_key,
        retrain_token=_clean(os.getenv("RETRAIN_TOKEN")),
        admin_email=_clean(os.getenv("ADMIN_EMAIL")).lower(),
        # The password is only trimmed of outer spaces (quotes could be part of it).
        admin_password=(os.getenv("ADMIN_PASSWORD") or "").strip(),
        admin_name=_clean(os.getenv("ADMIN_NAME")) or "Site Admin",
    )


settings = load_settings()
