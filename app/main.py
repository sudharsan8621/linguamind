"""FastAPI application entry point."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.sessions import SessionMiddleware
from app.auth import NeedLogin
from app.config import settings
from app.routers import (
    accounts,
    admin,
    admin_content,
    admin_models,
    chat,
    grammar,
    health,
    internal,
    learner,
    mistakes,
    pages,
    placement,
    progress,
    reading,
    vocab,
    writing,
)
from app.startup import run_startup
from app.web import BASE_DIR, render
log = logging.getLogger("linguamind.main")
@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Runs once when the server boots: tables, admin account, seed data, first model training.
    await run_in_threadpool(run_startup)
    yield
    log.info("%s is shutting down", settings.app_name)
# API docs are switched off: this is a server-rendered site, not a public API.
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)
# Signed session cookie (only the user id, CSRF token and flash messages are stored in it).
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    session_cookie="lm_session",
    max_age=60 * 60 * 24 * 14,
    same_site="lax",
    https_only=settings.env == "production",
)
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
        "form-action 'self'; frame-ancestors 'none'; base-uri 'self'",
    )
    if request.url.path.startswith("/static"):
        # CSS links carry ?v=<app version>, so a one-day browser cache is safe and faster on mobile.
        response.headers.setdefault("Cache-Control", "public, max-age=86400")
    else:
        # Pages are personal: do not let the browser keep them after logout.
        response.headers.setdefault("Cache-Control", "no-store")
    return response
# Added last = outermost: compresses HTML and CSS responses (saves mobile data).
app.add_middleware(GZipMiddleware, minimum_size=800)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
FAVICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
    '<rect width="64" height="64" rx="14" fill="#e11d48"/>'
    '<text x="32" y="46" font-size="38" font-weight="700" text-anchor="middle" '
    'fill="#ffffff" font-family="Arial,sans-serif">L</text></svg>'
)
ROBOTS_TXT = (
    "User-agent: *\n"
    "Disallow: /admin\n"
    "Disallow: /internal\n"
    "Disallow: /account\n"
)
@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(
        content=FAVICON_SVG,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=86400"},
    )
@app.get("/robots.txt", include_in_schema=False)
def robots():
    return PlainTextResponse(ROBOTS_TXT, headers={"Cache-Control": "public, max-age=86400"})
app.include_router(health.router)
app.include_router(pages.router)
app.include_router(accounts.router)
app.include_router(learner.router)
app.include_router(placement.router)
app.include_router(vocab.router)
app.include_router(grammar.router)
app.include_router(writing.router)
app.include_router(reading.router)
app.include_router(chat.router)
app.include_router(mistakes.router)
app.include_router(progress.router)
app.include_router(admin.router)
app.include_router(admin_content.router)
app.include_router(admin_models.router)
app.include_router(internal.router)
# code -> (title, English message, Tamil message)
ERROR_TEXT = {
    403: ("Access denied", "You do not have permission to open this page.",
          "இந்தப் பக்கத்தைப் பார்க்க உங்களுக்கு அனுமதி இல்லை."),
    404: ("Page not found", "We could not find the page you were looking for.",
          "நீங்கள் தேடிய பக்கம் கிடைக்கவில்லை."),
    405: ("Method not allowed", "This page cannot be opened this way.",
          "இந்தப் பக்கத்தை இப்படித் திறக்க முடியாது."),
    422: ("Invalid request", "Some of the information sent was not valid.",
          "அனுப்பிய தகவலில் சில தவறுகள் உள்ளன."),
    429: ("Too many requests", "Please wait a little and try again.",
          "சிறிது நேரம் காத்திருந்து மீண்டும் முயலுங்கள்."),
    500: ("Something went wrong", "An unexpected error happened on our side. Please try again soon.",
          "ஏதோ தவறு நடந்துவிட்டது. சிறிது நேரம் கழித்து முயலுங்கள்."),
}
CSRF_TEXT = (
    "Form expired",
    "Your form session expired or was not valid. Please go back, reload the page and try again.",
    "படிவத்தின் நேரம் முடிந்துவிட்டது. பக்கத்தை மீண்டும் ஏற்றி முயலுங்கள்.",
)
def _error_context(code: int, detail=None):
    if code == 403 and detail == "csrf":
        title, message, tamil = CSRF_TEXT
    else:
        title, message, tamil = ERROR_TEXT.get(code, ERROR_TEXT[500])
    return {"code": code, "title": title, "message": message, "tamil": tamil, "active": ""}
@app.exception_handler(NeedLogin)
async def need_login_handler(_request: Request, exc: NeedLogin):
    return RedirectResponse(exc.location, status_code=303)
@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    context = _error_context(exc.status_code, exc.detail)
    return await run_in_threadpool(render, request, "error.html", context, exc.status_code)
@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, _exc: RequestValidationError):
    return await run_in_threadpool(render, request, "error.html", _error_context(422), 422)
@app.exception_handler(Exception)
async def server_error_handler(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    try:
        return await run_in_threadpool(render, request, "error.html", _error_context(500), 500)
    except Exception:  # noqa: BLE001 - last-resort page if even the template fails
        return HTMLResponse("<h1>500 - Something went wrong</h1><p>Please try again soon.</p>", status_code=500)
