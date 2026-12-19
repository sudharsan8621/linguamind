"""Writing Practice pages: /writing, /writing/submit, /writing/result/{id}."""
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app import writing_service
from app.auth import require_user
from app.database import get_db
from app.models.user import User
from app.security import verify_csrf
from app.web import render

router = APIRouter()


def _home(request: Request, user: User, db: Session, text: str = "", error: str = "",
          prompt: int = 0, status: int = 200):
    ctx = writing_service.home_data(db, user.id)
    ctx.update({
        "active": "dashboard", "text": text, "error": error, "selected": prompt,
        "prompts": writing_service.PROMPTS, "min_words": writing_service.MIN_WORDS,
        "max_chars": writing_service.MAX_CHARS,
    })
    return render(request, "writing_home.html", ctx, status_code=status)


@router.get("/writing")
def writing_home(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    return _home(request, user, db)


@router.post("/writing/submit")
def writing_submit(
    request: Request,
    text: str = Form(""),
    prompt: str = Form("0"),
    csrf_token: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    p = writing_service.prompt_index(prompt)
    cleaned, error = writing_service.validate(text)
    if error:
        return _home(request, user, db, text=cleaned, error=error, prompt=p, status=400)
    sub = writing_service.submit_and_save(db, user, cleaned, p)
    return RedirectResponse(f"/writing/result/{sub.id}", status_code=303)


@router.get("/writing/result/{sub_id}")
def writing_result(sub_id: int, request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    data = writing_service.get_result(db, user.id, sub_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Result not found")
    data["active"] = "dashboard"
    return render(request, "writing_result.html", data)
