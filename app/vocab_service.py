"""Vocabulary Builder workflow: daily words, due cards, grading and word lists.

The SM-2 maths lives in app/srs.py. This file only talks to the database.
"""
import random
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app import srs
from app.constants import LEVELS
from app.models.content import Word
from app.models.learning import Interaction
from app.models.user import User
from app.models.vocab import WordProgress

DAILY_NEW = 5  # new words offered every day
MAX_NEW_PER_DAY = 30  # even with "learn more" a learner cannot add more than this
MAX_CARD_SECONDS = 120.0  # a learner who walks away is not counted as very slow
XP_REMEMBERED = 2
XP_FORGOT = 1
PER_PAGE = 20
STATUS_FILTERS = ("all", "due", "new", "learning", "mastered")


def _today():
    return datetime.utcnow().date()


def _today_start():
    return datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)


def introduced_today(db, user_id):
    return (
        db.execute(
            select(func.count(WordProgress.id))
            .where(WordProgress.user_id == user_id)
            .where(WordProgress.introduced_on == _today())
        ).scalar()
        or 0
    )


def get_stats(db, user_id):
    """Numbers for the Vocabulary home page."""
    now = datetime.utcnow()
    rows = db.execute(
        select(WordProgress.review_count, WordProgress.interval_days, WordProgress.due_at)
        .join(Word, Word.id == WordProgress.word_id)
        .where(WordProgress.user_id == user_id)
        .where(Word.is_active.is_(True))
    ).all()
    counts = {"new": 0, "learning": 0, "mastered": 0}
    due = 0
    for review_count, interval, due_at in rows:
        counts[srs.status_of(review_count, interval)] += 1
        if due_at <= now:
            due += 1
    reviewed_today = (
        db.execute(
            select(func.count(Interaction.id))
            .where(Interaction.user_id == user_id)
            .where(Interaction.kind == "vocab")
            .where(Interaction.created_at >= _today_start())
        ).scalar()
        or 0
    )
    new_today = introduced_today(db, user_id)
    return {
        "total": len(rows),
        "new": counts["new"],
        "learning": counts["learning"],
        "mastered": counts["mastered"],
        "due": due,
        "reviewed_today": reviewed_today,
        "introduced_today": new_today,
        "daily_left": max(0, DAILY_NEW - new_today),
        "can_add_more": new_today < MAX_NEW_PER_DAY,
    }


def pick_new_words(db, level, user_id, count):
    """Random words the learner has not met yet, from the learner's level first.

    If the level is used up we go to the nearest levels (a lower level before a higher one).
    """
    idx = LEVELS.index(level) if level in LEVELS else 0
    order = sorted(range(len(LEVELS)), key=lambda i: (abs(i - idx), i > idx))
    taken = select(WordProgress.word_id).where(WordProgress.user_id == user_id)
    chosen = []
    for i in order:
        need = count - len(chosen)
        if need <= 0:
            break
        ids = (
            db.execute(
                select(Word.id)
                .where(Word.is_active.is_(True))
                .where(Word.level == LEVELS[i])
                .where(Word.id.not_in(taken))
            )
            .scalars()
            .all()
        )
        if ids:
            chosen += random.sample(ids, min(need, len(ids)))
    if not chosen:
        return []
    rows = db.execute(select(Word).where(Word.id.in_(chosen))).scalars().all()
    by_id = {w.id: w for w in rows}
    return [by_id[i] for i in chosen if i in by_id]


def introduce(db, user_id, level, count=DAILY_NEW):
    """Give the learner new words. New cards are due immediately, so they can be reviewed now."""
    room = MAX_NEW_PER_DAY - introduced_today(db, user_id)
    count = min(count, room)
    if count <= 0:
        return []
    words = pick_new_words(db, level, user_id, count)
    now = datetime.utcnow()
    for word in words:
        db.add(
            WordProgress(
                user_id=user_id,
                word_id=word.id,
                introduced_on=now.date(),
                due_at=now,
            )
        )
    try:
        db.commit()
    except IntegrityError:  # a double click added the same word twice
        db.rollback()
        return []
    return words


def todays_words(db, user_id):
    """(Word, WordProgress) pairs the learner met today."""
    return db.execute(
        select(Word, WordProgress)
        .join(WordProgress, WordProgress.word_id == Word.id)
        .where(WordProgress.user_id == user_id)
        .where(WordProgress.introduced_on == _today())
        .where(Word.is_active.is_(True))
        .order_by(WordProgress.id)
    ).all()


def due_count(db, user_id):
    return (
        db.execute(
            select(func.count(WordProgress.id))
            .join(Word, Word.id == WordProgress.word_id)
            .where(WordProgress.user_id == user_id)
            .where(WordProgress.due_at <= datetime.utcnow())
            .where(Word.is_active.is_(True))
        ).scalar()
        or 0
    )


def next_due(db, user_id):
    """The card to show now: the one that has waited longest. Returns (progress, word) or None."""
    row = db.execute(
        select(WordProgress, Word)
        .join(Word, Word.id == WordProgress.word_id)
        .where(WordProgress.user_id == user_id)
        .where(WordProgress.due_at <= datetime.utcnow())
        .where(Word.is_active.is_(True))
        .order_by(WordProgress.due_at, WordProgress.id)
        .limit(1)
    ).first()
    if row is None:
        return None
    return row[0], row[1]


def mark_shown(db, progress):
    progress.shown_at = datetime.utcnow()
    db.commit()


def grade_card(db, user_id, word_id, grade, token):
    """Apply one grade. Returns a result dict, or None if the request is stale or invalid.

    `token` is the review_count the page was rendered with. If the card was already graded
    (double click, old tab, back button) the token no longer matches and nothing is counted.
    """
    quality = srs.GRADES.get(grade)
    if quality is None:
        return None
    now = datetime.utcnow()
    row = db.execute(
        select(WordProgress, Word)
        .join(Word, Word.id == WordProgress.word_id)
        .where(WordProgress.user_id == user_id)
        .where(WordProgress.word_id == word_id)
        .with_for_update(of=WordProgress)  # two requests at once: the second waits
    ).first()
    if row is None:
        return None
    progress, word = row
    if progress.review_count != token or progress.due_at > now:
        return None

    result = srs.review(progress.ease, progress.interval_days, progress.repetitions, quality)
    elapsed = None
    if progress.shown_at is not None:
        elapsed = round(min(max((now - progress.shown_at).total_seconds(), 1.0), MAX_CARD_SECONDS), 1)

    progress.ease = result["ease"]
    progress.interval_days = result["interval"]
    progress.repetitions = result["reps"]
    progress.due_at = srs.due_at_for(result["interval"], now)
    progress.last_reviewed_at = now
    progress.review_count = (progress.review_count or 0) + 1
    progress.shown_at = None
    if result["lapsed"]:
        progress.lapses = (progress.lapses or 0) + 1

    user = db.get(User, user_id)
    level = user.level if user is not None else None
    # Every review is saved as training data (kind "vocab"; the level model only reads "placement").
    db.add(
        Interaction(
            user_id=user_id,
            session_ref=f"vocab-{user_id}-{now.strftime('%Y%m%d')}",
            kind="vocab",
            question_id=word.id,
            level=word.level,
            topic="vocabulary",
            chosen=str(quality),
            correct=not result["lapsed"],
            time_taken=elapsed,
            user_level=level if level in LEVELS else None,
            is_synthetic=False,
        )
    )
    if user is not None:
        user.xp = (user.xp or 0) + (XP_FORGOT if result["lapsed"] else XP_REMEMBERED)
    db.commit()
    return {
        "word": word.word,
        "lapsed": result["lapsed"],
        "next": srs.describe_interval(result["interval"]),
    }


def _filters(status, now):
    if status == "due":
        return [WordProgress.due_at <= now]
    if status == "new":
        return [WordProgress.review_count == 0]
    if status == "learning":
        return [WordProgress.review_count > 0, WordProgress.interval_days < srs.MASTERED_DAYS]
    if status == "mastered":
        return [WordProgress.review_count > 0, WordProgress.interval_days >= srs.MASTERED_DAYS]
    return []


def list_words(db, user_id, status, page):
    """One page of the learner's words. Returns (items, total, page, pages)."""
    now = datetime.utcnow()
    if status not in STATUS_FILTERS:
        status = "all"
    conditions = [
        WordProgress.user_id == user_id,
        Word.is_active.is_(True),
    ] + _filters(status, now)

    total = (
        db.execute(
            select(func.count(WordProgress.id))
            .join(Word, Word.id == WordProgress.word_id)
            .where(*conditions)
        ).scalar()
        or 0
    )
    pages = max(1, -(-total // PER_PAGE))
    page = min(max(page, 1), pages)
    rows = db.execute(
        select(Word, WordProgress)
        .join(WordProgress, WordProgress.word_id == Word.id)
        .where(*conditions)
        .order_by(WordProgress.due_at, WordProgress.id)
        .offset((page - 1) * PER_PAGE)
        .limit(PER_PAGE)
    ).all()

    items = []
    for word, progress in rows:
        state = srs.status_of(progress.review_count, progress.interval_days)
        if progress.due_at <= now:
            due_text = "due now"
        else:
            due_text = progress.due_at.strftime("%d %b")
        items.append(
            {
                "word": word.word,
                "pos": word.pos,
                "level": word.level,
                "tamil": word.tamil,
                "pronunciation": word.pronunciation_ta,
                "status": state,
                "due": due_text,
                "reviews": progress.review_count,
                "lapses": progress.lapses,
            }
        )
    return items, total, page, pages
