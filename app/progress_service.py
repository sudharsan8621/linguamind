"""Progress: daily streak, XP levels, badges, weekly points and the leaderboard.

Streak and weekly points are calculated from the activity logs (answers, writing,
reading), so they stay correct even though every module saves XP in its own way.
Days are counted in Indian time (IST) so the streak ends at local midnight.
"""
import logging
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select

from app.charts import bar_chart_svg
from app.ml.weak_topics import topic_label
from app.models.learning import Interaction, PlacementSession
from app.models.reading import ReadingAttempt
from app.models.user import User
from app.models.vocab import WordProgress
from app.models.writing import TextSubmission

log = logging.getLogger("linguamind.progress")

IST = timezone(timedelta(hours=5, minutes=30))
XP_PER_LEVEL = 100
HISTORY_DAYS = 400

# weekly points: effort counts, but a right answer earns more
POINT_CORRECT = 2
POINT_WRONG = 1
POINT_GRAMMAR = 3
POINT_WRITING = 6
POINT_READING = 5
POINT_READING_CORRECT = 2

# (from XP level, English rank, Tamil rank)
RANKS = [
    (1, "Starter", "தொடக்கம்"),
    (3, "Explorer", "ஆராய்பவர்"),
    (5, "Learner", "கற்பவர்"),
    (8, "Achiever", "சாதனையாளர்"),
    (12, "Scholar", "அறிஞர்"),
    (20, "Master", "தேர்ந்தவர்"),
]

# (key, title, Tamil title, description, stat key, target)
BADGES = [
    ("level_found", "Level Finder", "நிலை கண்டவர்", "Finish the placement test.", "placement", 1),
    ("words_10", "Word Collector", "சொல் சேகரிப்பாளர்", "Learn 10 vocabulary words.", "words", 10),
    ("words_50", "Word Master", "சொல் மாஸ்டர்", "Learn 50 vocabulary words.", "words", 50),
    ("grammar_5", "Grammar Guru", "இலக்கண குரு", "Check 5 texts with the Grammar Checker.", "grammar", 5),
    ("writer_3", "Young Writer", "இளம் எழுத்தாளர்", "Submit 3 pieces of writing.", "writing", 3),
    ("star_writer", "Star Writer", "நட்சத்திர எழுத்தாளர்", "Get a writing score of 80 or more.", "best_writing", 80),
    ("reader_3", "Bookworm", "புத்தகப் புழு", "Finish 3 reading passages.", "reading", 3),
    ("sharp_reader", "Sharp Reader", "கூர்மையான வாசகர்", "Answer every question right in one passage.", "perfect_reading", 1),
    ("practice_10", "Practice Champ", "பயிற்சி வீரர்", "Answer 10 practice questions correctly.", "practice_correct", 10),
    ("streak_3", "3-Day Streak", "3 நாள் தொடர்", "Learn 3 days in a row.", "best_streak", 3),
    ("streak_7", "Week Warrior", "வார வீரர்", "Learn 7 days in a row.", "best_streak", 7),
    ("streak_30", "Monthly Master", "மாத மாஸ்டர்", "Learn 30 days in a row.", "best_streak", 30),
    ("xp_100", "100 XP", "100 XP", "Earn 100 XP.", "xp", 100),
    ("xp_500", "500 XP", "500 XP", "Earn 500 XP.", "xp", 500),
    ("xp_1000", "1000 XP", "1000 XP", "Earn 1000 XP.", "xp", 1000),
]


# ---------- dates (IST) ----------
def local_today():
    return datetime.now(IST).date()


def _to_local_date(stamp):
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)  # stored times are UTC
    return stamp.astimezone(IST).date()


def local_day_start_utc(day):
    """Naive UTC datetime of local midnight of `day` (to compare with created_at columns)."""
    local = datetime(day.year, day.month, day.day, tzinfo=IST)
    return local.astimezone(timezone.utc).replace(tzinfo=None)


def week_start(today=None):
    today = today or local_today()
    return today - timedelta(days=today.weekday())  # Monday


# ---------- streak ----------
def activity_counter(db, user_id, days=HISTORY_DAYS):
    """Counter: local date -> number of learning activities that day."""
    since = datetime.utcnow() - timedelta(days=days)
    sources = [
        select(Interaction.created_at).where(
            Interaction.user_id == user_id,
            Interaction.is_synthetic.is_(False),
            Interaction.created_at >= since,
        ),
        select(TextSubmission.created_at).where(
            TextSubmission.user_id == user_id,
            TextSubmission.is_synthetic.is_(False),
            TextSubmission.created_at >= since,
        ),
        select(ReadingAttempt.created_at).where(
            ReadingAttempt.user_id == user_id,
            ReadingAttempt.created_at >= since,
        ),
    ]
    counter = Counter()
    for stmt in sources:
        for (stamp,) in db.execute(stmt.limit(20000)).all():
            if stamp is not None:
                counter[_to_local_date(stamp)] += 1
    return counter


def streak_numbers(days, today):
    """(current streak, longest streak) from a set of active dates."""
    if not days:
        return 0, 0
    ordered = sorted(days)
    longest = run = 1
    for prev, cur in zip(ordered, ordered[1:]):
        run = run + 1 if (cur - prev).days == 1 else 1
        longest = max(longest, run)
    # the streak is still alive if the learner was active today or yesterday
    anchor = today if today in days else today - timedelta(days=1)
    current = 0
    while anchor in days:
        current += 1
        anchor -= timedelta(days=1)
    return current, longest


def sync_progress(db, row):
    """Refresh streak fields on the user row. Never raises. Returns the activity counter."""
    try:
        counter = activity_counter(db, row.id)
        current, longest = streak_numbers(set(counter), local_today())
        best = max(row.best_streak or 0, longest, current)
        last = max(counter) if counter else row.last_active_on
        if (row.streak_days, row.best_streak, row.last_active_on) != (current, best, last):
            row.streak_days = current
            row.best_streak = best
            row.last_active_on = last
            db.commit()
        return counter
    except Exception as exc:  # noqa: BLE001 - progress must never break a page
        db.rollback()
        log.error("Could not sync progress for user %s: %s", getattr(row, "id", "?"), exc)
        return Counter()


# ---------- XP ----------
def xp_info(xp):
    xp = max(int(xp or 0), 0)
    level = xp // XP_PER_LEVEL + 1
    into = xp % XP_PER_LEVEL
    title, title_ta = RANKS[0][1], RANKS[0][2]
    for start, en, ta in RANKS:
        if level >= start:
            title, title_ta = en, ta
    return {
        "xp": xp,
        "level": level,
        "into": into,
        "need": XP_PER_LEVEL - into,
        "title": title,
        "title_ta": title_ta,
    }


# ---------- badges ----------
def _count(db, stmt):
    return int(db.scalar(stmt) or 0)


def badge_stats(db, row):
    uid = row.id
    real_text = (TextSubmission.user_id == uid, TextSubmission.is_synthetic.is_(False))
    stats = {
        "xp": int(row.xp or 0),
        "best_streak": int(row.best_streak or 0),
        "placement": 1 if row.placement_done else 0,
    }
    stats["words"] = _count(
        db, select(func.count(WordProgress.id)).where(WordProgress.user_id == uid, WordProgress.repetitions >= 1)
    )
    stats["grammar"] = _count(
        db, select(func.count(TextSubmission.id)).where(*real_text, TextSubmission.kind == "grammar")
    )
    stats["writing"] = _count(
        db, select(func.count(TextSubmission.id)).where(*real_text, TextSubmission.kind == "writing")
    )
    stats["best_writing"] = int(
        db.scalar(select(func.max(TextSubmission.score)).where(*real_text, TextSubmission.kind == "writing")) or 0
    )
    stats["reading"] = _count(
        db, select(func.count(ReadingAttempt.id)).where(ReadingAttempt.user_id == uid)
    )
    stats["perfect_reading"] = _count(
        db,
        select(func.count(ReadingAttempt.id)).where(
            ReadingAttempt.user_id == uid,
            ReadingAttempt.total > 0,
            ReadingAttempt.correct_count == ReadingAttempt.total,
        ),
    )
    stats["practice_correct"] = _count(
        db,
        select(func.count(Interaction.id)).where(
            Interaction.user_id == uid,
            Interaction.is_synthetic.is_(False),
            Interaction.kind == "practice",
            Interaction.correct.is_(True),
        ),
    )
    return stats


def badges_for(stats):
    result = []
    for key, title, title_ta, text, stat_key, target in BADGES:
        value = int(stats.get(stat_key, 0))
        result.append(
            {
                "key": key,
                "title": title,
                "title_ta": title_ta,
                "text": text,
                "value": min(value, target),
                "target": target,
                "earned": value >= target,
                "pct": min(100, int(100 * value / target)) if target else 100,
            }
        )
    return result


# ---------- weekly points and leaderboard ----------
def _only(stmt, column, user_id):
    return stmt.where(column == user_id) if user_id is not None else stmt


def weekly_points(db, since_utc, user_id=None):
    """Counter: user id -> points since `since_utc` (right answer 2, wrong 1, writing 6 ...)."""
    totals = Counter()
    answers = select(
        Interaction.user_id,
        func.sum(case((Interaction.correct.is_(True), POINT_CORRECT), else_=POINT_WRONG)),
    ).where(
        Interaction.user_id.is_not(None),
        Interaction.is_synthetic.is_(False),
        Interaction.created_at >= since_utc,
    )
    texts = select(
        TextSubmission.user_id,
        func.sum(case((TextSubmission.kind == "writing", POINT_WRITING), else_=POINT_GRAMMAR)),
    ).where(
        TextSubmission.user_id.is_not(None),
        TextSubmission.is_synthetic.is_(False),
        TextSubmission.created_at >= since_utc,
    )
    reading = select(
        ReadingAttempt.user_id,
        func.sum(POINT_READING + ReadingAttempt.correct_count * POINT_READING_CORRECT),
    ).where(ReadingAttempt.created_at >= since_utc)
    for stmt, column in (
        (answers.group_by(Interaction.user_id), Interaction.user_id),
        (texts.group_by(TextSubmission.user_id), TextSubmission.user_id),
        (reading.group_by(ReadingAttempt.user_id), ReadingAttempt.user_id),
    ):
        for uid, points in db.execute(_only(stmt, column, user_id)).all():
            totals[uid] += int(points or 0)
    return totals


def display_name(full_name):
    """Privacy: first name plus the first letter of the last name."""
    parts = (full_name or "Learner").split()
    if len(parts) > 1:
        return f"{parts[0]} {parts[-1][0].upper()}."
    return parts[0] if parts else "Learner"


def leaderboard(db, me_id, limit=20):
    today = local_today()
    start_day = week_start(today)
    totals = weekly_points(db, local_day_start_utc(start_day))
    ids = [uid for uid, pts in totals.items() if pts > 0]
    users = {}
    if ids:
        for u in db.scalars(
            select(User).where(User.id.in_(ids), User.is_active.is_(True), User.role == "learner")
        ).all():
            users[u.id] = u
    ranked = sorted(((uid, totals[uid]) for uid in users), key=lambda item: (-item[1], item[0]))
    rows = []
    rank, last = 0, None
    for pos, (uid, points) in enumerate(ranked, start=1):
        if points != last:
            rank, last = pos, points
        u = users[uid]
        rows.append(
            {
                "rank": rank,
                "name": display_name(u.full_name),
                "points": points,
                "level": u.level,
                "streak": u.streak_days or 0,
                "is_me": uid == me_id,
            }
        )
    me = next((r for r in rows if r["is_me"]), None)
    end_day = start_day + timedelta(days=6)
    return {
        "rows": rows[:limit],
        "me": me,
        "me_outside": bool(me and me not in rows[:limit]),
        "total_players": len(rows),
        "week_label": f"{start_day.strftime('%d %b')} – {end_day.strftime('%d %b')}",
        "days_left": 6 - today.weekday(),
    }


# ---------- page data ----------
def dashboard_extras(db, row):
    """Small numbers for the dashboard (also refreshes the streak)."""
    counter = sync_progress(db, row)
    stats = badge_stats(db, row)
    earned = sum(1 for b in badges_for(stats) if b["earned"])
    since = local_day_start_utc(week_start())
    points = weekly_points(db, since, row.id).get(row.id, 0)
    return {
        "badges_earned": earned,
        "badges_total": len(BADGES),
        "week_points": points,
        "active_today": local_today() in counter,
        "rank": xp_info(row.xp),
    }


def _topic_accuracy(db, user_id, days=60, limit=8):
    since = datetime.utcnow() - timedelta(days=days)
    right = func.sum(case((Interaction.correct.is_(True), 1), else_=0))
    rows = db.execute(
        select(Interaction.topic, func.count(Interaction.id), right)
        .where(
            Interaction.user_id == user_id,
            Interaction.is_synthetic.is_(False),
            Interaction.topic.is_not(None),
            Interaction.created_at >= since,
        )
        .group_by(Interaction.topic)
        .order_by(func.count(Interaction.id).desc())
        .limit(limit)
    ).all()
    result = []
    for topic, count, correct in rows:
        count = int(count or 0)
        result.append(
            {
                "topic": topic,
                "label": topic_label(topic),
                "attempts": count,
                "accuracy": round(100.0 * int(correct or 0) / count) if count else 0,
            }
        )
    result.sort(key=lambda r: r["accuracy"])
    return result


def progress_overview(db, row):
    """Everything the /progress page shows."""
    counter = sync_progress(db, row)
    today = local_today()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    activity_chart = bar_chart_svg(
        [d.strftime("%a") for d in days], [counter.get(d, 0) for d in days], "Activities in the last 7 days"
    )

    writing_rows = db.execute(
        select(TextSubmission.score, TextSubmission.created_at)
        .where(
            TextSubmission.user_id == row.id,
            TextSubmission.is_synthetic.is_(False),
            TextSubmission.kind == "writing",
            TextSubmission.score.is_not(None),
        )
        .order_by(TextSubmission.created_at.desc())
        .limit(8)
    ).all()[::-1]
    writing_chart = (
        bar_chart_svg(
            [_to_local_date(r[1]).strftime("%d/%m") for r in writing_rows],
            [round(r[0]) for r in writing_rows],
            "Writing scores",
        )
        if writing_rows
        else ""
    )

    reading_rows = db.execute(
        select(ReadingAttempt.correct_count, ReadingAttempt.total, ReadingAttempt.created_at)
        .where(ReadingAttempt.user_id == row.id, ReadingAttempt.total > 0)
        .order_by(ReadingAttempt.created_at.desc())
        .limit(8)
    ).all()[::-1]
    reading_chart = (
        bar_chart_svg(
            [_to_local_date(r[2]).strftime("%d/%m") for r in reading_rows],
            [round(100.0 * r[0] / r[1]) for r in reading_rows],
            "Reading scores",
        )
        if reading_rows
        else ""
    )

    stats = badge_stats(db, row)
    badges = badges_for(stats)
    avg_writing = db.scalar(
        select(func.avg(TextSubmission.score)).where(
            TextSubmission.user_id == row.id,
            TextSubmission.is_synthetic.is_(False),
            TextSubmission.kind == "writing",
            TextSubmission.score.is_not(None),
        )
    )
    avg_reading = db.scalar(
        select(func.avg(ReadingAttempt.correct_count * 100.0 / ReadingAttempt.total)).where(
            ReadingAttempt.user_id == row.id, ReadingAttempt.total > 0
        )
    )
    answers_total = _count(
        db,
        select(func.count(Interaction.id)).where(
            Interaction.user_id == row.id, Interaction.is_synthetic.is_(False)
        ),
    )
    answers_right = _count(
        db,
        select(func.count(Interaction.id)).where(
            Interaction.user_id == row.id,
            Interaction.is_synthetic.is_(False),
            Interaction.correct.is_(True),
        ),
    )
    placements = db.execute(
        select(PlacementSession.final_level, PlacementSession.finished_at)
        .where(
            PlacementSession.user_id == row.id,
            PlacementSession.status == "finished",
            PlacementSession.final_level.is_not(None),
        )
        .order_by(PlacementSession.finished_at.desc())
        .limit(5)
    ).all()
    points = weekly_points(db, local_day_start_utc(week_start()), row.id).get(row.id, 0)
    return {
        "rank": xp_info(row.xp),
        "streak": row.streak_days or 0,
        "best_streak": row.best_streak or 0,
        "active_today": today in counter,
        "week_points": points,
        "activity_chart": activity_chart,
        "writing_chart": writing_chart,
        "reading_chart": reading_chart,
        "topics": _topic_accuracy(db, row.id),
        "badges": badges,
        "badges_earned": sum(1 for b in badges if b["earned"]),
        "stats": stats,
        "avg_writing": round(avg_writing) if avg_writing is not None else None,
        "avg_reading": round(avg_reading) if avg_reading is not None else None,
        "answers_total": answers_total,
        "answers_accuracy": round(100.0 * answers_right / answers_total) if answers_total else 0,
        "placements": [
            {"level": lvl, "when": _to_local_date(when).strftime("%d %b %Y") if when else ""}
            for lvl, when in placements
        ],
    }
