"""Progress page (streak, XP, badges, charts) and the weekly leaderboard."""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app import progress_service
from app.auth import require_user
from app.constants import LEVEL_INFO
from app.database import get_db
from app.models.user import User
from app.web import render

router = APIRouter()


@router.get("/progress")
def progress_home(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    row = db.get(User, user.id)
    data = progress_service.progress_overview(db, row)
    level_en, level_ta = LEVEL_INFO.get(row.level, LEVEL_INFO["A1"])
    data.update({"active": "progress", "user": row, "level_en": level_en, "level_ta": level_ta})
    return render(request, "progress_home.html", data)


@router.get("/leaderboard")
def leaderboard_page(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    row = db.get(User, user.id)
    progress_service.sync_progress(db, row)
    data = dict(progress_service.leaderboard(db, row.id))
    data.update({"active": "leaderboard", "user": row, "rank": progress_service.xp_info(row.xp)})
    return render(request, "leaderboard.html", data)
