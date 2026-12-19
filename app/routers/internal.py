"""Secured endpoints for the daily GitHub Actions cron job.

Both endpoints need the secret RETRAIN_TOKEN (header X-Retrain-Token or
Authorization: Bearer ...). They use no cookies, so there is nothing for CSRF to protect.
"""
import asyncio
import hmac
import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.config import settings
from app.ml import retrain
from app.security import client_ip

log = logging.getLogger("linguamind.internal")

router = APIRouter(prefix="/internal")


def _submitted_token(request: Request) -> str:
    token = request.headers.get("x-retrain-token", "")
    if not token:
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth[7:]
    return token.strip()


def _token_ok(request: Request) -> bool:
    expected = settings.retrain_token
    if not expected:
        log.warning("RETRAIN_TOKEN is not set, so /internal endpoints are disabled.")
        return False
    # constant-time comparison: the response time does not leak how many characters matched
    return hmac.compare_digest(_submitted_token(request).encode("utf-8"), expected.encode("utf-8"))


async def _forbidden(request: Request):
    log.warning("Rejected /internal request from %s", client_ip(request))
    await asyncio.sleep(1)  # slows down token guessing
    return JSONResponse({"detail": "forbidden"}, status_code=403)


@router.post("/retrain")
async def start_retrain(request: Request):
    if not _token_ok(request):
        return await _forbidden(request)
    started, message = retrain.start("daily")
    code = 202 if started or "already" in message else 503
    return JSONResponse({"started": started, "message": message, "status": retrain.get_state()}, status_code=code)


@router.get("/retrain/status")
async def retrain_status(request: Request):
    if not _token_ok(request):
        return await _forbidden(request)
    return JSONResponse(retrain.get_state())
