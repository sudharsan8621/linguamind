"""SM-2 style spaced repetition. Pure functions: no database and no web code here.

Idea: a word you remember well is shown again after a longer and longer gap
(1 day, 6 days, then the gap is multiplied by the "ease factor"). A word you forget
comes back soon and its ease factor drops, so it is repeated more often.
"""
from datetime import timedelta

MIN_EASE = 1.3
MAX_INTERVAL = 365
MASTERED_DAYS = 21  # a word with a gap of 3 weeks or more counts as "mastered"

# button -> SM-2 quality score (0-5). Below 3 means "forgotten".
GRADES = {"again": 1, "hard": 3, "good": 4, "easy": 5}
# (key, English label, Tamil label)
GRADE_LABELS = [
    ("again", "Again", "மறந்துவிட்டேன்"),
    ("hard", "Hard", "கடினம்"),
    ("good", "Good", "நினைவிருக்கிறது"),
    ("easy", "Easy", "மிக எளிது"),
]


def review(ease, interval, reps, quality):
    """Return the new state after one review: dict(ease, interval, reps, lapsed)."""
    if quality < 3:
        # Forgotten: start again and make this word a bit "harder" for the future.
        return {"ease": max(MIN_EASE, ease - 0.2), "interval": 0, "reps": 0, "lapsed": True}

    # The classic SM-2 ease update. quality 4 keeps it, 5 raises it, 3 lowers it.
    d = 5 - quality
    new_ease = max(MIN_EASE, ease + 0.1 - d * (0.08 + d * 0.02))
    new_reps = reps + 1
    if new_reps == 1:
        days = 1
    elif new_reps == 2:
        days = 6 if quality >= 4 else 3
    else:
        # Hard grows slowly, Easy gets a bonus. The gap always grows by at least one day.
        factor = 1.2 if quality == 3 else new_ease * (1.3 if quality == 5 else 1.0)
        days = max(interval + 1, round(interval * factor))
    return {
        "ease": round(new_ease, 3),
        "interval": min(days, MAX_INTERVAL),
        "reps": new_reps,
        "lapsed": False,
    }


def due_at_for(days, now):
    """A forgotten card (0 days) is due right now, so it returns at the end of today's queue.

    Other cards become due at the START of their day (00:00 UTC, about 5:30 am in India),
    so a word reviewed at 3 pm is not hidden until 3 pm the next day.
    """
    if days <= 0:
        return now
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return midnight + timedelta(days=days)


def describe_interval(days):
    if days <= 0:
        return "soon"
    if days == 1:
        return "tomorrow"
    if days < 30:
        return f"in {days} days"
    if days < 365:
        months = max(1, round(days / 30))
        return f"in {months} month{'' if months == 1 else 's'}"
    return "in 1 year"


def status_of(review_count, interval):
    """new = never reviewed, learning = short gaps, mastered = gap of 3 weeks or more."""
    if not review_count:
        return "new"
    if interval >= MASTERED_DAYS:
        return "mastered"
    return "learning"


def preview(ease, interval, reps):
    """What each button would do. Shown under the buttons as 'next review: ...'."""
    items = []
    for key, label, tamil in GRADE_LABELS:
        result = review(ease, interval, reps, GRADES[key])
        items.append(
            {
                "key": key,
                "label": label,
                "tamil": tamil,
                "when": describe_interval(result["interval"]),
            }
        )
    return items
