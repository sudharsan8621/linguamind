"""Register, login and logout."""
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import flash, load_user, login_user, logout_user
from app.database import get_db
from app.models.user import User
from app.security import (
    client_ip,
    clear_failures,
    dummy_hash,
    hash_password,
    login_blocked,
    record_attempt,
    register_blocked,
    verify_csrf,
    verify_password,
)
from app.validators import validate_email, validate_name, validate_password
from app.web import render

log = logging.getLogger("linguamind.accounts")
router = APIRouter()


def _safe_next(value: str) -> str:
    """Only allow redirects to a path on this site (blocks open-redirect tricks)."""
    if (
        not value
        or not value.startswith("/")
        or value.startswith("//")
        or "\\" in value
        or "\n" in value
        or "\r" in value
    ):
        return "/dashboard"
    return value


# ------------------------------- Register -----------------------------------
def _register_page(request, form, errors, status=200):
    return render(
        request,
        "register.html",
        {"active": "register", "form": form, "errors": errors},
        status_code=status,
    )


@router.get("/register")
def register_form(request: Request):
    if load_user(request):
        return RedirectResponse("/dashboard", status_code=303)
    return _register_page(request, {}, {})


@router.post("/register")
def register_submit(
    request: Request,
    full_name: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
    confirm: str = Form(""),
    csrf_token: str = Form(""),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    ip = client_ip(request)
    if register_blocked(db, ip):
        return _register_page(
            request, {}, {"form": "Too many sign-up attempts from this network. Please try again in an hour."}, 429
        )
    record_attempt(db, "register", ip, "", True)

    name, name_error = validate_name(full_name)
    email_clean, email_error = validate_email(email)
    errors = {}
    if name_error:
        errors["full_name"] = name_error
    if email_error:
        errors["email"] = email_error
    password_error = validate_password(password)
    if password_error:
        errors["password"] = password_error
    elif password != confirm:
        errors["confirm"] = "The two passwords are not the same."
    form = {"full_name": name, "email": email_clean}
    if errors:
        return _register_page(request, form, errors, 400)

    if db.query(User.id).filter(User.email == email_clean).first() is not None:
        return _register_page(request, form, {"email": "This email is already registered. Please log in."}, 400)

    user = User(
        email=email_clean,
        full_name=name,
        password_hash=hash_password(password),
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:  # two sign-ups with the same email at the same moment
        db.rollback()
        return _register_page(request, form, {"email": "This email is already registered. Please log in."}, 400)

    login_user(request, user)
    flash(request, "Welcome to LinguaMind! Your account is ready.", "success")
    log.info("New learner registered: user id %s", user.id)
    return RedirectResponse("/dashboard", status_code=303)


# -------------------------------- Login -------------------------------------
def _login_page(request, email, next_url, error, status=200):
    return render(
        request,
        "login.html",
        {"active": "login", "email": email, "next": next_url, "error": error},
        status_code=status,
    )


@router.get("/login")
def login_form(request: Request, next: str = ""):
    if load_user(request):
        return RedirectResponse("/dashboard", status_code=303)
    return _login_page(request, "", _safe_next(next) if next else "", None)


@router.post("/login")
def login_submit(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    next: str = Form(""),
    csrf_token: str = Form(""),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    ip = client_ip(request)
    email_clean = email.strip().lower()[:254]
    next_url = _safe_next(next) if next else ""

    if login_blocked(db, ip, email_clean):
        return _login_page(
            request, email_clean, next_url,
            "Too many failed attempts. Please wait 15 minutes and try again.", 429,
        )

    user = db.query(User).filter(User.email == email_clean).first()
    # Always run one password check so the response time does not reveal if the email exists.
    password_ok = verify_password(password[:128], user.password_hash if user else dummy_hash())

    if user is None or not password_ok:
        record_attempt(db, "login", ip, email_clean, False)
        return _login_page(request, email_clean, next_url, "Email or password is not correct.", 400)
    if not user.is_active:
        return _login_page(
            request, email_clean, next_url,
            "This account has been disabled. Please contact the admin.", 403,
        )

    clear_failures(db, "login", email_clean)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    login_user(request, user)
    flash(request, f"Welcome back, {user.first_name}!", "success")
    return RedirectResponse(_safe_next(next_url), status_code=303)


# -------------------------------- Logout ------------------------------------
@router.post("/logout")
def logout(request: Request, csrf_token: str = Form("")):
    verify_csrf(request, csrf_token)
    logout_user(request)
    flash(request, "You have been logged out. See you soon!", "info")
    return RedirectResponse("/", status_code=303)
