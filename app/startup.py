"""Everything that must happen when the server boots (tables now; seeding/training in later phases)."""
import logging
import time
from datetime import datetime, timezone

from app import database
from app.config import settings
from app.models.app_meta import AppMeta

log = logging.getLogger("linguamind.startup")


def _set_meta(db, key, value):
    row = db.get(AppMeta, key)
    if row is None:
        db.add(AppMeta(key=key, value=value))
    else:
        row.value = value


def record_boot():
    """Count server starts in app_meta. Proves the database can be read and written."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with database.SessionLocal() as db:
        row = db.get(AppMeta, "boot_count")
        count = int(row.value) + 1 if row is not None else 1
        _set_meta(db, "boot_count", str(count))
        if db.get(AppMeta, "first_boot_at") is None:
            _set_meta(db, "first_boot_at", now)
        _set_meta(db, "last_boot_at", now)
        db.commit()
    return count


def get_boot_info():
    """Return boot info for the home page, or None if the database is unavailable."""
    if database.SessionLocal is None:
        return None
    try:
        with database.SessionLocal() as db:
            rows = {r.key: r.value for r in db.query(AppMeta).all()}
        return {
            "boot_count": rows.get("boot_count", "0"),
            "first_boot_at": rows.get("first_boot_at", "-"),
            "last_boot_at": rows.get("last_boot_at", "-"),
        }
    except Exception as exc:  # noqa: BLE001
        log.error("Could not read boot info: %s", exc)
        return None


def run_startup():
    log.info("=== %s v%s starting (env=%s) ===", settings.app_name, settings.app_version, settings.env)
    if database.engine is None:
        log.warning("No DATABASE_URL: starting in degraded mode (no database).")
        return
    # Neon may be asleep (auto-suspend); the first connection can need a few tries.
    for attempt in range(1, 4):
        try:
            database.init_db()
            log.info("Database tables are ready.")
            count = record_boot()
            log.info("Startup complete. This is boot #%s.", count)
            return
        except Exception as exc:  # noqa: BLE001
            log.error("Startup database step failed (attempt %s/3): %s", attempt, exc)
            if attempt < 3:
                time.sleep(3)
    log.error("Database is not reachable. The app keeps running in degraded mode; check /health.")
