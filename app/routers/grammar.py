"""Grammar Checker pages: /grammar, /grammar/check, /grammar/result/{id}."""
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app import grammar_service
from app.auth import require_user
from app.database import get_db
from app.ml import grammar_rules
from app.models.user import User
from app.security import verify_csrf
from app.web import render

router = APIRouter()


def _home(request: Request, user: User, db: Session, text: str = "", error: str = "", status: int = 200):
    ctx = grammar_service.home_data(db, user.id)
    ctx.update({
        "active": "dashboard", "text": text, "error": error,
        "max_text": grammar_rules.MAX_TEXT, "categories": grammar_rules.CATEGORY_INFO,
    })
    return render(request, "grammar_home.html", ctx, status_code=status)


@router.get("/grammar")
def grammar_home(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    return _home(request, user, db)


@router.post("/grammar/check")
def grammar_check(
    request: Request,
    text: str = Form(""),
    csrf_token: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    cleaned, error = grammar_service.validate(text)
    if error:
        return _home(request, user, db, text=cleaned, error=error, status=400)
    sub = grammar_service.check_and_save(db, user, cleaned)
    return RedirectResponse(f"/grammar/result/{sub.id}", status_code=303)


@router.get("/grammar/result/{sub_id}")
def grammar_result(sub_id: int, request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    data = grammar_service.get_result(db, user.id, sub_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Result not found")
    data["active"] = "dashboard"
    return render(request, "grammar_result.html", data)
