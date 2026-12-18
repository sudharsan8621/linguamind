"""FastAPI application entry point."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.routers import health, pages
from app.startup import run_startup
from app.web import BASE_DIR, render

log = logging.getLogger("linguamind.main")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Runs once when the server boots: tables, (later) seeding and first model training.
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

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
app.include_router(health.router)
app.include_router(pages.router)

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


def _error_context(code: int):
    title, message, tamil = ERROR_TEXT.get(code, ERROR_TEXT[500])
    return {"code": code, "title": title, "message": message, "tamil": tamil, "active": ""}


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    return render(request, "error.html", _error_context(exc.status_code), status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, _exc: RequestValidationError):
    return render(request, "error.html", _error_context(422), status_code=422)


@app.exception_handler(Exception)
async def server_error_handler(request: Request, exc: Exception):
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    try:
        return render(request, "error.html", _error_context(500), status_code=500)
    except Exception:  # noqa: BLE001 - last-resort page if even the template fails
        return HTMLResponse("<h1>500 - Something went wrong</h1><p>Please try again soon.</p>", status_code=500)
