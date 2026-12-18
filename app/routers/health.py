"""/health - used by Render's health check and by you to verify the database."""
from datetime import datetime, timezone

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import check_db

router = APIRouter()


@router.get("/health")
def health():
    # Always HTTP 200 while the web server is alive, so a sleeping Neon database
    # never makes Render kill the service. "status" tells you if the database is down.
    db = check_db()
    return JSONResponse(
        {
            "status": "ok" if db.ok else "degraded",
            "app": settings.app_name,
            "version": settings.app_version,
            "environment": settings.env,
            "database": {
                "connected": db.ok,
                "latency_ms": db.latency_ms,
                "detail": db.detail,
            },
            "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    )
