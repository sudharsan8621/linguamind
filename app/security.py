"""Password hashing, CSRF tokens and database-backed rate limiting."""
import hashlib
import hmac
import os
import random
import secrets
from datetime import datetime, timedelta, timezone
from functools import lru_cache

from fastapi import HTTPException, Request
from sqlalchemy import delete, func
from sqlalchemy.orm import Session

from app.models.login_attempt import LoginAttempt

# ---------------------------------------------------------------------------
# Password hashing: PBKDF2-HMAC-SHA256 from the standard library.
# The iteration count is stored inside the hash, so it can be raised later.
# ---------------------------------------------------------------------------
PBKDF2_ITERATIONS = 260_000
ALGORITHM = "pbkdf2_sha256"


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"{ALGORITHM}${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        iterations = int(iterations)
        if algorithm != ALGORITHM or not 1000 <= iterations <= 2_000_000:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), iterations
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, AttributeError):
        return False


@lru_cache(maxsize=1)
def dummy_hash() -> str:
    """Used when the email is unknown, so login takes the same time either way."""
    return hash_password("not-a-real-password-1")


# ---------------------------------------------------------------------------
# CSRF protection: one random token per session, checked on every POST form.
# ---------------------------------------------------------------------------
def get_csrf_token(request: Request) -> str:
    session = request.scope.get("session")
    if session is None:
        return ""
    token = session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf"] = token
    return token


def verify_csrf(request: Request, submitted: str) -> None:
    session = request.scope.get("session") or {}
    expected = session.get("csrf")
    if not expected or not submitted or not hmac.compare_digest(str(expected), str(submitted)):
        raise HTTPException(status_code=403, detail="csrf")


def client_ip(request: Request) -> str:
    # uvicorn runs with --proxy-headers, so this is the real visitor address on Render.
    return request.client.host if request.client else "unknown"


# ---------------------------------------------------------------------------
# Rate limiting. Attempts are stored in the login_attempts table (ORM only).
# ---------------------------------------------------------------------------
MAX_LOGIN_FAILS_PER_EMAIL = 5
MAX_LOGIN_FAILS_PER_IP = 20
MAX_REGISTER_PER_IP_PER_HOUR = 10
MAX_PASSWORD_FAILS = 5
LOCK_MINUTES = 15


def _since(minutes: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(minutes=minutes)


def _count(db: Session, kind: str, minutes: int, key=None, ip=None, success=None) -> int:
    query = db.query(func.count(LoginAttempt.id)).filter(
        LoginAttempt.kind == kind, LoginAttempt.created_at >= _since(minutes)
    )
    if key is not None:
        query = query.filter(LoginAttempt.key == key)
    if ip is not None:
        query = query.filter(LoginAttempt.ip == ip)
    if success is not None:
        query = query.filter(LoginAttempt.success == success)
    return query.scalar() or 0


def record_attempt(db: Session, kind: str, ip: str, key: str, success: bool) -> None:
    db.add(LoginAttempt(kind=kind, ip=(ip or "")[:64], key=(key or "")[:255], success=success))
    db.commit()
    if random.random() < 0.02:  # now and then remove rows older than two days
        db.execute(delete(LoginAttempt).where(LoginAttempt.created_at < _since(60 * 48)))
        db.commit()


def clear_failures(db: Session, kind: str, key: str) -> None:
    db.execute(
        delete(LoginAttempt).where(
            LoginAttempt.kind == kind, LoginAttempt.key == key, LoginAttempt.success.is_(False)
        )
    )
    db.commit()


def login_blocked(db: Session, ip: str, email: str) -> bool:
    return (
        _count(db, "login", LOCK_MINUTES, key=email, success=False) >= MAX_LOGIN_FAILS_PER_EMAIL
        or _count(db, "login", LOCK_MINUTES, ip=ip, success=False) >= MAX_LOGIN_FAILS_PER_IP
    )


def register_blocked(db: Session, ip: str) -> bool:
    return _count(db, "register", 60, ip=ip) >= MAX_REGISTER_PER_IP_PER_HOUR


def password_change_blocked(db: Session, user_id: int) -> bool:
    return _count(db, "password", LOCK_MINUTES, key=str(user_id), success=False) >= MAX_PASSWORD_FAILS
