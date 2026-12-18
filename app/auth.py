"""Session helpers: who is logged in, role checks and flash messages."""
import logging
from urllib.parse import quote

from fastapi import HTTPException, Request

from app import database
from app.constants import ROLE_ADMIN
from app.models.user import User

log = logging.getLogger("linguamind.auth")


class NeedLogin(Exception):
    """Raised by require_user; main.py turns it into a redirect to /login."""

    def __init__(self, location: str):
        super().__init__(location)
        self.location = location


def load_user(request: Request):
    """Return the logged-in, active User (or None). Cached for the request."""
    state = request.state
    if getattr(state, "user_loaded", False):
        return state.user
    user = None
    session = request.scope.get("session") or {}
    uid = session.get("uid")
    if uid and database.SessionLocal is not None:
        try:
            with database.SessionLocal() as db:
                found = db.get(User, int(uid))
                if found is not None and found.is_active:
                    user = found
        except Exception as exc:  # noqa: BLE001 - a DB problem must not crash error pages
            log.error("Could not load the session user: %s", exc)
    state.user = user
    state.user_loaded = True
    return user


def require_user(request: Request) -> User:
    user = load_user(request)
    if user is None:
        target = "/login"
        if request.method == "GET":
            path = request.url.path + ("?" + request.url.query if request.url.query else "")
            target = "/login?next=" + quote(path, safe="")
        raise NeedLogin(target)
    return user


def require_admin(request: Request) -> User:
    user = require_user(request)
    if user.role != ROLE_ADMIN:
        raise HTTPException(status_code=403, detail="admin only")
    return user


def login_user(request: Request, user: User) -> None:
    """Start a fresh session (prevents session fixation) and remember the user id."""
    session = request.scope["session"]
    session.clear()
    session["uid"] = user.id
    request.state.user = user
    request.state.user_loaded = True


def logout_user(request: Request) -> None:
    session = request.scope.get("session")
    if session is not None:
        session.clear()
    request.state.user = None
    request.state.user_loaded = True


def flash(request: Request, message: str, category: str = "info") -> None:
    session = request.scope.get("session")
    if session is None:
        return
    items = list(session.get("_flash", []))
    items.append([category, message])
    session["_flash"] = items[-5:]


def pop_flashes(request: Request):
    session = request.scope.get("session")
    if session is None:
        return []
    return [(item[0], item[1]) for item in session.pop("_flash", []) if len(item) == 2]
