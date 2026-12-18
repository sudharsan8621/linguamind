"""Shared Jinja2 environment so every router renders templates the same way."""
from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.config import settings

BASE_DIR = Path(__file__).resolve().parent

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
templates.env.globals.update(
    app_name=settings.app_name,
    app_version=settings.app_version,
)


def render(request: Request, name: str, context: dict = None, status_code: int = 200):
    """Render a template. Autoescaping is on for .html files (protects against XSS)."""
    return templates.TemplateResponse(request, name, context or {}, status_code=status_code)
