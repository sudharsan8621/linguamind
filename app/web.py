"""Shared Jinja2 environment so every router renders templates the same way."""
import logging
from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.auth import load_user, pop_flashes
from app.config import settings
from app.security import get_csrf_token
from app.topics import topic_name

log = logging.getLogger("linguamind.web")

BASE_DIR = Path(__file__).resolve().parent

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.globals.update(
    app_name=settings.app_name,
    app_version=settings.app_version,
    topic_name=topic_name,
)


def render(request: Request, name: str, context: dict = None, status_code: int = 200):
    """Render a template. Autoescaping is on for .html files (protects against XSS).

    Every page automatically gets: current_user, csrf_token and flashes.
    """
    ctx = dict(context or {})
    if "current_user" not in ctx:
        try:
            ctx["current_user"] = load_user(request)
        except Exception as exc:  # noqa: BLE001
            log.error("render: could not load user: %s", exc)
            ctx["current_user"] = None
    ctx.setdefault("csrf_token", get_csrf_token(request))
    ctx.setdefault("flashes", pop_flashes(request))
    ctx.setdefault("active", "")
    return templates.TemplateResponse(request, name, ctx, status_code=status_code)
