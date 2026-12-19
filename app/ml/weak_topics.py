"""Weak topic detection and lesson recommendation (local ML, no external AI).

Weak topic score (per learner and topic):
  * every answer gets a weight that halves every 14 days, so old mistakes fade away;
  * the error rate is smoothed with the error rate of ALL learners on that topic
    (a Bayesian prior), so "1 wrong out of 1" is not a disaster and hard topics are
    noticed early. The prior is recomputed from the database, so it improves every day
    as more learners answer questions.

Lesson recommendation:
  * TF-IDF vectors of every lesson and of the learner's weak topics (plus the text of
    the questions they got wrong);
  * cosine similarity + exact topic match + level fit give the final lesson score.
"""
import logging
import time
from datetime import datetime, timedelta

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel
from sqlalchemy import case, func, select

from app.constants import LEVELS
from app.models.content import Lesson, Question
from app.models.learning import Interaction

log = logging.getLogger("linguamind.weak_topics")

HALF_LIFE_DAYS = 14.0  # an answer counts half as much after 14 days
PRIOR_STRENGTH = 4.0  # how many "virtual answers" the prior is worth
DEFAULT_ERROR = 0.35  # error rate assumed for a topic nobody has answered yet
MIN_SCORE = 0.30  # topics below this are not shown as weak
REAL_WEIGHT = 2.0  # real learner answers count double (same idea as model training)
SYNTH_WEIGHT = 1.0
PROMPT_KINDS = ("placement", "practice", "grammar")  # kinds whose question_id points to questions.id

_PRIOR_TTL = 600  # seconds
_prior_cache = {"at": 0.0, "data": {}}


def topic_label(key):
    """present_simple -> Present simple."""
    text = (key or "general").replace("_", " ").strip()
    return (text[:1].upper() + text[1:]) if text else "General"


def global_topic_error(db):
    """Smoothed error rate of every topic over all learners (cached for 10 minutes)."""
    now = time.time()
    if _prior_cache["data"] and now - _prior_cache["at"] < _PRIOR_TTL:
        return _prior_cache["data"]
    wrong_expr = func.sum(case((Interaction.correct.is_(False), 1), else_=0))
    rows = db.execute(
        select(Interaction.topic, Interaction.is_synthetic, func.count(Interaction.id), wrong_expr)
        .where(Interaction.topic.is_not(None))
        .group_by(Interaction.topic, Interaction.is_synthetic)
    ).all()
    totals = {}
    for topic, synthetic, count, wrong in rows:
        weight = SYNTH_WEIGHT if synthetic else REAL_WEIGHT
        entry = totals.setdefault(topic, [0.0, 0.0])
        entry[0] += weight * float(count or 0)
        entry[1] += weight * float(wrong or 0)
    data = {}
    for topic, (total, wrong) in totals.items():
        # 10 virtual answers at the default rate keep tiny samples calm
        data[topic] = (wrong + DEFAULT_ERROR * 10) / (total + 10)
    _prior_cache["at"] = now
    _prior_cache["data"] = data
    return data


def weak_topics(db, user_id, days=60, limit=6):
    """Return the learner's weakest topics, weakest first."""
    now = datetime.utcnow()
    since = now - timedelta(days=days)
    rows = db.execute(
        select(Interaction.topic, Interaction.correct, Interaction.created_at).where(
            Interaction.user_id == user_id,
            Interaction.is_synthetic.is_(False),
            Interaction.topic.is_not(None),
            Interaction.created_at >= since,
        )
    ).all()
    if not rows:
        return []
    prior = global_topic_error(db)
    stats = {}
    for topic, correct, created in rows:
        age_days = max((now - created).total_seconds() / 86400.0, 0.0)
        weight = 0.5 ** (age_days / HALF_LIFE_DAYS)  # exponential time decay
        item = stats.setdefault(
            topic, {"n": 0, "wrong": 0, "w_all": 0.0, "w_wrong": 0.0, "last": created}
        )
        item["n"] += 1
        item["w_all"] += weight
        if not correct:
            item["wrong"] += 1
            item["w_wrong"] += weight
        if created > item["last"]:
            item["last"] = created
    result = []
    for topic, item in stats.items():
        if item["wrong"] == 0:
            continue
        p = prior.get(topic, DEFAULT_ERROR)
        # smoothed, time-decayed error rate
        score = (item["w_wrong"] + PRIOR_STRENGTH * p) / (item["w_all"] + PRIOR_STRENGTH)
        if score < MIN_SCORE:
            continue
        severity = "high" if score >= 0.6 else "medium" if score >= 0.45 else "low"
        result.append(
            {
                "topic": topic,
                "label": topic_label(topic),
                "attempts": item["n"],
                "wrong": item["wrong"],
                "accuracy": round(100.0 * (item["n"] - item["wrong"]) / item["n"]),
                "score": round(score, 3),
                "pct": int(round(score * 100)),
                "severity": severity,
                "last": item["last"],
            }
        )
    result.sort(key=lambda r: (-r["score"], -r["wrong"], r["topic"]))
    return result[:limit]


def _level_fit(lesson_level, user_level):
    try:
        diff = LEVELS.index(lesson_level) - LEVELS.index(user_level)
    except ValueError:
        return 0.5
    if diff == 0:
        return 1.0
    if abs(diff) == 1:
        return 0.8
    if diff == -2:
        return 0.5
    return 0.3


def _wrong_prompts(db, user_id, topics):
    """Text of the questions the learner got wrong, grouped by topic (for TF-IDF)."""
    rows = db.execute(
        select(Interaction.question_id)
        .where(
            Interaction.user_id == user_id,
            Interaction.is_synthetic.is_(False),
            Interaction.correct.is_(False),
            Interaction.kind.in_(PROMPT_KINDS),
            Interaction.question_id.is_not(None),
            Interaction.topic.in_(topics),
        )
        .order_by(Interaction.created_at.desc())
        .limit(40)
    ).all()
    ids = [r[0] for r in rows]
    if not ids:
        return {}
    found = db.execute(
        select(Question.topic, Question.prompt).where(Question.id.in_(ids))
    ).all()
    by_topic = {}
    for topic, prompt in found:
        by_topic.setdefault(topic, []).append(prompt)
    return by_topic


def recommend_lessons(db, user, weak, limit=4):
    """Pick the lessons that fit the learner's weak topics best."""
    if not weak:
        return []
    lessons = db.scalars(
        select(Lesson).where(Lesson.is_active.is_(True)).order_by(Lesson.position, Lesson.id)
    ).all()
    if not lessons:
        return []
    top = weak[:4]
    prompts = _wrong_prompts(db, user.id, [w["topic"] for w in top])
    docs = [
        f"{l.title} {(l.topic or '').replace('_', ' ')} {l.summary or ''} {(l.body or '')[:800]}"
        for l in lessons
    ]
    queries = [
        " ".join([w["label"]] * 2 + prompts.get(w["topic"], [])[:8]) for w in top
    ]
    try:
        # TF-IDF: rare, meaningful words weigh more than common ones
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        matrix = vectorizer.fit_transform(docs + queries)
        sims = linear_kernel(matrix[len(docs):], matrix[: len(docs)])  # queries x lessons
    except ValueError:  # empty vocabulary
        sims = None

    scored = []
    for li, lesson in enumerate(lessons):
        best, best_topic = 0.0, None
        for qi, w in enumerate(top):
            cosine = float(sims[qi][li]) if sims is not None else 0.0
            exact = 1.0 if lesson.topic == w["topic"] else 0.0
            value = w["score"] * (0.6 * exact + 0.4 * min(1.0, cosine * 3.0))
            if value > best:
                best, best_topic = value, w
        if best_topic is None:
            continue
        final = best * (0.6 + 0.4 * _level_fit(lesson.level, user.level))
        if final < 0.08:
            continue
        scored.append(
            {
                "lesson": lesson,
                "topic": best_topic["topic"],
                "label": best_topic["label"],
                "score": round(final, 3),
                "pct": min(99, int(round(final * 100))),
                "reason": f"Because of your mistakes in {best_topic['label']}",
            }
        )
    scored.sort(key=lambda r: -r["score"])
    return scored[:limit]
