"""Vocabulary Builder pages: home, today's words, review cards, my words."""
from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app import srs
from app import vocab_service as svc
from app.auth import flash, require_user
from app.charts import bar_chart_svg
from app.constants import LEVEL_INFO
from app.database import get_db
from app.models.user import User
from app.security import verify_csrf
from app.web import render

router = APIRouter()


@router.get("/vocab")
def vocab_home(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    stats = svc.get_stats(db, user.id)
    chart = ""
    if stats["total"]:
        try:
            chart = bar_chart_svg(
                ["New", "Learning", "Mastered"],
                [stats["new"], stats["learning"], stats["mastered"]],
                "Your words by stage",
            )
        except Exception:  # noqa: BLE001 - the page still works without the chart
            chart = ""
    level_en, level_ta = LEVEL_INFO.get(user.level, LEVEL_INFO["A1"])
    context = {
        "active": "dashboard",
        "user": user,
        "stats": stats,
        "chart": chart,
        "level_en": level_en,
        "level_ta": level_ta,
        "daily_new": svc.DAILY_NEW,
        "max_new": svc.MAX_NEW_PER_DAY,
    }
    return render(request, "vocab_home.html", context)


@router.post("/vocab/new")
def vocab_new(
    request: Request,
    more: str = Form(""),
    csrf_token: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    already = svc.introduced_today(db, user.id)
    # First press gives the daily 5. After that, "more" gives 5 extra words each time.
    if already >= svc.DAILY_NEW and not more:
        return RedirectResponse("/vocab/today", status_code=303)
    words = svc.introduce(db, user.id, user.level, svc.DAILY_NEW)
    if not words:
        if already >= svc.MAX_NEW_PER_DAY:
            flash(request, "You reached today's limit of new words. Come back tomorrow!", "info")
        else:
            flash(request, "There are no new words left at your level right now.", "info")
        return RedirectResponse("/vocab", status_code=303)
    flash(request, f"{len(words)} new words added. Study them, then start the review.", "success")
    return RedirectResponse("/vocab/today", status_code=303)


@router.get("/vocab/today")
def vocab_today(request: Request, user: User = Depends(require_user), db: Session = Depends(get_db)):
    rows = svc.todays_words(db, user.id)
    if not rows:
        flash(request, "You have no words for today yet. Press \"Get today's words\".", "info")
        return RedirectResponse("/vocab", status_code=303)
    context = {
        "active": "dashboard",
        "user": user,
        "words": [word for word, _ in rows],
        "due": svc.due_count(db, user.id),
    }
    return render(request, "vocab_today.html", context)


@router.get("/vocab/review")
def vocab_review(
    request: Request,
    show: str = "",
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    item = svc.next_due(db, user.id)
    if item is None:
        done = svc.get_stats(db, user.id)["reviewed_today"]
        if done:
            flash(request, "All cards are done for now. Great work!", "success")
        else:
            flash(request, "No cards are due. Get today's words first, or come back later.", "info")
        return RedirectResponse("/vocab", status_code=303)
    progress, word = item
    reveal = show == "1"
    if not reveal:
        svc.mark_shown(db, progress)  # start the timer when the front of the card is shown
    context = {
        "active": "dashboard",
        "user": user,
        "word": word,
        "reveal": reveal,
        "token": progress.review_count,
        "previews": srs.preview(progress.ease, progress.interval_days, progress.repetitions),
        "due": svc.due_count(db, user.id),
    }
    return render(request, "vocab_review.html", context)


@router.post("/vocab/grade")
def vocab_grade(
    request: Request,
    word_id: str = Form(""),
    grade: str = Form(""),
    token: str = Form(""),
    csrf_token: str = Form(""),
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    verify_csrf(request, csrf_token)
    try:
        wid = int(word_id)
        tok = int(token)
    except ValueError:
        return RedirectResponse("/vocab/review", status_code=303)
    result = svc.grade_card(db, user.id, wid, grade, tok)
    if result is not None:
        if result["lapsed"]:
            flash(request, f"\"{result['word']}\" will come back soon.", "info")
        else:
            flash(request, f"Good! \"{result['word']}\" comes back {result['next']}.", "success")
    return RedirectResponse("/vocab/review", status_code=303)


@router.get("/vocab/words")
def vocab_words(
    request: Request,
    status: str = "all",
    page: int = 1,
    user: User = Depends(require_user),
    db: Session = Depends(get_db),
):
    if status not in svc.STATUS_FILTERS:
        status = "all"
    items, total, page, pages = svc.list_words(db, user.id, status, page)
    context = {
        "active": "dashboard",
        "user": user,
        "items": items,
        "total": total,
        "page": page,
        "pages": pages,
        "status": status,
        "filters": svc.STATUS_FILTERS,
    }
    return render(request, "vocab_words.html", context)
