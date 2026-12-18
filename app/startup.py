"""Everything that must happen when the server boots (tables, admin account, seed data, first ML model)."""
import logging
import time
from datetime import datetime, timezone

from app import database
from app.config import settings
from app.constants import ROLE_ADMIN
from app.ml.bootstrap import ensure_models
from app.models.app_meta import AppMeta
from app.models.user import User
from app.security import hash_password
from app.seed.loader import seed_if_empty
from app.validators import validate_email, validate_password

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


def ensure_admin():
    """Create the first admin from ADMIN_EMAIL / ADMIN_PASSWORD (only if it does not exist yet)."""
    if not settings.admin_email or not settings.admin_password:
        log.info("ADMIN_EMAIL / ADMIN_PASSWORD not set - no admin account is created automatically.")
        return
    email, email_error = validate_email(settings.admin_email)
    if email_error:
        log.error("ADMIN_EMAIL is not valid (%s). Admin was not created.", email_error)
        return
    with database.SessionLocal() as db:
        user = db.query(User).filter(User.email == email).first()
        if user is None:
            password_error = validate_password(settings.admin_password)
            if password_error:
                log.error("ADMIN_PASSWORD is too weak (%s). Admin was not created.", password_error)
                return
            db.add(
                User(
                    email=email,
                    full_name=settings.admin_name[:60],
                    password_hash=hash_password(settings.admin_password),
                    role=ROLE_ADMIN,
                    placement_done=True,
                    level="C2",
                )
            )
            db.commit()
            log.info("Admin account created for %s", email)
        elif user.role != ROLE_ADMIN or not user.is_active:
            user.role = ROLE_ADMIN
            user.is_active = True
            db.commit()
            log.info("Existing account %s was promoted to admin.", email)
        else:
            log.info("Admin account %s already exists.", email)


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
            ensure_admin()
            seed_if_empty()  # fills empty content tables (never raises)
            ensure_models()  # synthetic data + first level model if none exists (never raises)
            count = record_boot()
            log.info("Startup complete. This is boot #%s.", count)
            return
        except Exception as exc:  # noqa: BLE001
            log.error("Startup database step failed (attempt %s/3): %s", attempt, exc)
            if attempt < 3:
                time.sleep(3)
    log.error("Database is not reachable. The app keeps running in degraded mode; check /health.")
