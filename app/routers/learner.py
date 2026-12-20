"""Pages for logged-in learners: dashboard and account settings."""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app import progress_service, vocab_service
from app.auth import flash, require_user
from app.constants import LEVEL_INFO
from app.database import get_db
from app.models.user import User
from app.security import (
    client_ip,
    clear_failures,
    hash_password,
    password_change_blocked,
    record_attempt,
    verify_csrf,
    verify_password,
)
from app.validators import validate_name, validate_password
from app.web import render

router = APIRouter()

# Learning modules shown on the dashboard.
MODULES = [
    {"key": "placement", "title": "Placement Test", "tamil": "நிலை தேர்வு",
     "text": "Find your level from A1 to C2.", "url": "/placement"},
    {"key": "vocab", "title": "Vocabulary Builder", "tamil": "சொல்லகராதி",
     "text": "Daily words with spaced repetition.", "url": "/vocab"},
    {"key": "grammar", "title": "Grammar Checker", "tamil": "இலக்கணச் சரிபார்ப்பு",
     "text": "Find and understand your mistakes.", "url": "/grammar"},
    {"key": "writing", "title": "Writing Practice", "tamil": "எழுத்துப் பயிற்சி",
     "text": "Write and get a score with feedback.", "url": "/writing"},
    {"key": "reading", "title": "Reading Practice", "tamil": "வாசிப்புப் பயிற்சி",
     "text": "Passages that match your level.", "url": "/reading"},
    {"key": "mistakes", "title": "Mistake Tracker", "tamil": "தவறு கண்காணிப்பு",
     "text": "Weak topics and the next lessons for you.", "url": "/mistakes"},
]


@router.get("/dashboard")
def dashboard(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    row = db.get(User, user.id)
    extras = progress_service.dashboard_extras(db, row)  # also refreshes the streak
    level_en, level_ta = LEVEL_INFO.get(row.level, LEVEL_INFO["A1"])
    context = {
        "active": "dashboard",
        "user": row,
        "level_en": level_en,
        "level_ta": level_ta,
        "xp_level": row.xp // 100 + 1,  # simple XP level: every 100 XP is one level
        "xp_into": row.xp % 100,
        "modules": MODULES,
        "vocab_due": vocab_service.due_count(db, row.id),
    }
    context.update(extras)
    return render(request, "dashboard.html", context)


def _account_page(request, user, name_value=None, profile_errors=None, pw_errors=None, status=200):
    return render(
        request,
        "account.html",
        {
            "active": "account",
            "user": user,
            "name_value": user.full_name if name_value is None else name_value,
            "profile_errors": profile_errors or {},
            "pw_errors": pw_errors or {},
        },
        status_code=status,
    )


@router.get("/account")
def account(request: Request, user: User = Depends(require_user)):
    return _account_page(request, user)


@router.post("/account/profile")
def update_profile(
    request: Request,
    full_name: str = Form(""),
    csrf_token: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    name, error = validate_name(full_name)
    if error:
        return _account_page(request, user, name_value=name, profile_errors={"full_name": error}, status=400)
    row = db.get(User, user.id)
    row.full_name = name
    db.commit()
    flash(request, "Your name was updated.", "success")
    return RedirectResponse("/account", status_code=303)


@router.post("/account/password")
def change_password(
    request: Request,
    current_password: str = Form(""),
    new_password: str = Form(""),
    confirm: str = Form(""),
    csrf_token: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    if password_change_blocked(db, user.id):
        return _account_page(
            request, user,
            pw_errors={"form": "Too many wrong attempts. Please wait 15 minutes and try again."}, status=429,
        )
    row = db.get(User, user.id)
    if not verify_password(current_password[:128], row.password_hash):
        record_attempt(db, "password", client_ip(request), str(user.id), False)
        return _account_page(request, user, pw_errors={"current_password": "Your current password is not correct."}, status=400)
    errors = {}
    error = validate_password(new_password)
    if error:
        errors["new_password"] = error
    elif new_password != confirm:
        errors["confirm"] = "The two passwords are not the same."
    elif new_password == current_password:
        errors["new_password"] = "The new password must be different from the old one."
    if errors:
        return _account_page(request, user, pw_errors=errors, status=400)
    row.password_hash = hash_password(new_password)
    db.commit()
    clear_failures(db, "password", str(user.id))
    flash(request, "Your password was changed.", "success")
    return RedirectResponse("/account", status_code=303)
