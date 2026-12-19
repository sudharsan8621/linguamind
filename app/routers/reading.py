"""Reading Practice pages: /reading, /reading/{id}, /reading/{id}/submit, /reading/result/{attempt_id}."""
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app import reading_service
from app.auth import require_user
from app.database import get_db
from app.models.user import User
from app.security import verify_csrf
from app.web import render

router = APIRouter()


@router.get("/reading")
def reading_home(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    ctx = reading_service.home_data(db, user)
    ctx["active"] = "dashboard"
    return render(request, "reading_home.html", ctx)


@router.get("/reading/result/{attempt_id}")
def reading_result(attempt_id: int, request: Request, user: User = Depends(require_user),
                   db: Session = Depends(get_db)):
    data = reading_service.get_result(db, user.id, attempt_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Result not found")
    data["active"] = "dashboard"
    return render(request, "reading_result.html", data)


@router.get("/reading/{passage_id}")
def reading_read(passage_id: int, request: Request, user: User = Depends(require_user),
                 db: Session = Depends(get_db)):
    passage = reading_service.get_passage(db, passage_id)
    if passage is None:
        raise HTTPException(status_code=404, detail="Passage not found")
    request.session["rd_start"] = reading_service.start_marker(passage.id)
    ctx = reading_service.read_data(db, user, passage)
    ctx["active"] = "dashboard"
    return render(request, "reading_read.html", ctx)


@router.post("/reading/{passage_id}/submit")
async def reading_submit(passage_id: int, request: Request, user: User = Depends(require_user),
                         db: Session = Depends(get_db)):
    form = await request.form()
    verify_csrf(request, str(form.get("csrf_token") or ""))
    passage = reading_service.get_passage(db, passage_id)
    if passage is None:
        raise HTTPException(status_code=404, detail="Passage not found")

    chosen = reading_service.read_chosen(form, passage)
    seconds = reading_service.elapsed_seconds(request.session.get("rd_start"), passage.id)
    attempt, error = reading_service.submit(db, user, passage, chosen, seconds)
    if attempt is None:
        ctx = reading_service.read_data(db, user, passage, chosen=chosen, error=error)
        ctx["active"] = "dashboard"
        return render(request, "reading_read.html", ctx, status_code=400)
    request.session.pop("rd_start", None)
    return RedirectResponse(f"/reading/result/{attempt.id}", status_code=303)
