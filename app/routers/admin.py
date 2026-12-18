"""Admin panel: overview with charts and user management. Content management arrives in Phase 3."""
import math
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.auth import flash, require_admin
from app.charts import bar_chart_svg
from app.constants import LEVELS, ROLES
from app.database import get_db
from app.models.user import User
from app.security import verify_csrf
from app.validators import clean_text
from app.web import render

# Every route in this router needs an admin; others get the 403 page.
router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])

PER_PAGE = 15


@router.get("")
def admin_home(request: Request, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)

    total = db.query(func.count(User.id)).scalar() or 0
    admins = db.query(func.count(User.id)).filter(User.role == "admin").scalar() or 0
    active_week = (
        db.query(func.count(User.id)).filter(User.last_login_at >= week_ago).scalar() or 0
    )
    new_week = db.query(func.count(User.id)).filter(User.created_at >= week_ago).scalar() or 0

    # Sign-ups per day for the last 7 days (bucketed in Python, in UTC).
    days = [(now - timedelta(days=i)).date() for i in range(6, -1, -1)]
    created = db.query(User.created_at).filter(User.created_at >= now - timedelta(days=8)).all()
    per_day = {d: 0 for d in days}
    for (stamp,) in created:
        day = stamp.astimezone(timezone.utc).date()
        if day in per_day:
            per_day[day] += 1
    signup_chart = bar_chart_svg(
        [d.strftime("%d %b") for d in days], [per_day[d] for d in days], "New sign-ups, last 7 days"
    )

    level_rows = dict(db.query(User.level, func.count(User.id)).group_by(User.level).all())
    level_chart = bar_chart_svg(LEVELS, [level_rows.get(lv, 0) for lv in LEVELS], "Learners by level")

    context = {
        "active": "admin",
        "stats": {
            "total": total,
            "learners": total - admins,
            "admins": admins,
            "active_week": active_week,
            "new_week": new_week,
        },
        "signup_chart": signup_chart,
        "level_chart": level_chart,
    }
    return render(request, "admin_home.html", context)


def _like_pattern(term: str) -> str:
    """Escape LIKE wildcards so the search text is matched literally."""
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


@router.get("/users")
def users(request: Request, q: str = "", page: int = 1, db: Session = Depends(get_db)):
    q = clean_text(q, 80)
    query = db.query(User)
    if q:
        pattern = _like_pattern(q)
        query = query.filter(
            or_(User.email.ilike(pattern, escape="\\"), User.full_name.ilike(pattern, escape="\\"))
        )
    total = query.count()
    pages = max(1, math.ceil(total / PER_PAGE))
    page = max(1, min(page, pages))
    rows = query.order_by(User.id.desc()).offset((page - 1) * PER_PAGE).limit(PER_PAGE).all()
    context = {
        "active": "admin_users",
        "rows": rows,
        "q": q,
        "page": page,
        "pages": pages,
        "total": total,
    }
    return render(request, "admin_users.html", context)


def _back_to_users(q: str, page: str) -> RedirectResponse:
    params = {}
    if clean_text(q, 80):
        params["q"] = clean_text(q, 80)
    if str(page).isdigit() and int(page) > 1:
        params["page"] = int(page)
    url = "/admin/users" + ("?" + urlencode(params) if params else "")
    return RedirectResponse(url, status_code=303)


@router.post("/users/{user_id}/active")
def toggle_active(
    user_id: int,
    request: Request,
    csrf_token: str = Form(""),
    q: str = Form(""),
    page: str = Form("1"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    target = db.get(User, user_id)
    if target is None:
        flash(request, "That user does not exist.", "error")
    elif target.id == admin.id:
        flash(request, "You cannot disable your own account.", "error")
    else:
        target.is_active = not target.is_active
        db.commit()
        state = "enabled" if target.is_active else "disabled"
        flash(request, f"{target.full_name} was {state}.", "success")
    return _back_to_users(q, page)


@router.post("/users/{user_id}/role")
def change_role(
    user_id: int,
    request: Request,
    role: str = Form(""),
    csrf_token: str = Form(""),
    q: str = Form(""),
    page: str = Form("1"),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    target = db.get(User, user_id)
    if role not in ROLES:
        flash(request, "That role is not valid.", "error")
    elif target is None:
        flash(request, "That user does not exist.", "error")
    elif target.id == admin.id:
        flash(request, "You cannot change your own role.", "error")
    else:
        target.role = role
        db.commit()
        flash(request, f"{target.full_name} is now a {role}.", "success")
    return _back_to_users(q, page)
