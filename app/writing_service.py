"""Writing Practice service: validate text, score it with the local writing model, save the result."""
import json
import re
from datetime import datetime
from typing import Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.charts import bar_chart_svg
from app.ml import grammar_rules, log, writing_model
from app.models.learning import Interaction
from app.models.user import User
from app.models.writing import TextSubmission

KIND = "writing"
MIN_WORDS = 15
MAX_CHARS = grammar_rules.MAX_TEXT
DAILY_XP_WRITINGS = 5     # only the first 5 writings of a day give XP (stops XP farming)
MAX_INTERACTIONS = 10

PROMPTS = [
    {"text": "Write about your daily routine.", "tamil": "உங்கள் அன்றாட வழக்கத்தைப் பற்றி எழுதுங்கள்."},
    {"text": "Describe your best friend.", "tamil": "உங்கள் சிறந்த நண்பரைப் பற்றி விவரியுங்கள்."},
    {"text": "Write about your family.", "tamil": "உங்கள் குடும்பத்தைப் பற்றி எழுதுங்கள்."},
    {"text": "What did you do last weekend?", "tamil": "கடந்த வார இறுதியில் என்ன செய்தீர்கள்?"},
    {"text": "Describe your village or city.", "tamil": "உங்கள் ஊர் அல்லது நகரத்தைப் பற்றி விவரியுங்கள்."},
    {"text": "Write about your favourite food.", "tamil": "உங்களுக்குப் பிடித்த உணவைப் பற்றி எழுதுங்கள்."},
    {"text": "What are your plans for the future?", "tamil": "உங்கள் எதிர்காலத் திட்டங்கள் என்ன?"},
    {"text": "Why do you want to learn English?", "tamil": "நீங்கள் ஏன் ஆங்கிலம் கற்க விரும்புகிறீர்கள்?"},
]

PART_NAMES = [
    ("grammar", "Grammar", "இலக்கணம்"),
    ("vocabulary", "Vocabulary range", "சொல் வளம்"),
    ("variety", "Sentence variety", "வாக்கிய வகை"),
    ("length", "Length", "நீளம்"),
]


def word_count(text: str) -> int:
    return len(re.findall(r"[A-Za-z']+", text or ""))


def prompt_index(value) -> int:
    try:
        i = int(value)
    except (TypeError, ValueError):
        return 0
    return i if 0 <= i < len(PROMPTS) else 0


def validate(text: str) -> Tuple[str, Optional[str]]:
    """Clean the text and return (clean_text, error_message or None)."""
    t = (text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "").strip()
    if len(t) > MAX_CHARS:
        return t, f"Your text is too long. Please use at most {MAX_CHARS} characters."
    n = word_count(t)
    if n < MIN_WORDS:
        return t, f"Please write at least {MIN_WORDS} English words (you wrote {n})."
    return t, None


def _load(raw: Optional[str]) -> dict:
    try:
        data = json.loads(raw or "{}")
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _cat_name(key: str) -> str:
    info = grammar_rules.CATEGORY_INFO.get(key)
    return info[0] if info else key


def submit_and_save(db: Session, user: User, text: str, prompt: int) -> TextSubmission:
    """Find grammar issues, score the text, store the result, give XP, log mistakes."""
    issues = sorted(
        (dict(i) for i in grammar_rules.check_text(text) if 0 <= i["start"] < i["end"] <= len(text)),
        key=lambda i: i["start"],
    )
    scored = writing_model.score_text(db, text, issues)   # model score + rubric parts + feedback
    corrected = grammar_rules.apply_fixes(text, issues) if issues else text
    label = grammar_rules.main_category(issues)

    day_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today = db.scalar(
        select(func.count(TextSubmission.id)).where(
            TextSubmission.user_id == user.id, TextSubmission.kind == KIND,
            TextSubmission.created_at >= day_start,
        )
    ) or 0
    xp = 0
    if today < DAILY_XP_WRITINGS:
        xp = 10 + int(scored["score"] // 10)   # 10 to 20 XP

    result = dict(scored)
    result.update({"issues": issues, "corrected": corrected, "prompt": prompt, "xp": xp})
    sub = TextSubmission(
        user_id=user.id, kind=KIND, text=text, label=label, score=scored["score"],
        result=json.dumps(result, ensure_ascii=False), model_version=scored.get("version"),
        is_synthetic=False, created_at=datetime.utcnow(),
    )
    db.add(sub)
    if xp:
        user.xp = (user.xp or 0) + xp
    db.flush()

    level = str(getattr(user, "level", None) or "A1")[:2]
    try:
        with db.begin_nested():
            for issue in issues[:MAX_INTERACTIONS]:
                db.add(Interaction(
                    user_id=user.id, session_ref=f"writing-{sub.id}", kind=KIND,
                    question_id=None, level=level, topic=issue.get("topic") or "spelling",
                    chosen="", correct=False, time_taken=0.0, user_level=level,
                    is_synthetic=False,
                ))
            db.flush()
    except Exception as exc:
        log(f"Writing interactions not saved: {exc}")
    db.commit()
    return sub


def _segments(text: str, issues: list) -> list:
    out, cursor = [], 0
    for n, issue in enumerate(issues, start=1):
        if issue["start"] < cursor or issue["end"] > len(text):
            continue
        if issue["start"] > cursor:
            out.append({"text": text[cursor:issue["start"]], "n": 0})
        out.append({"text": text[issue["start"]:issue["end"]], "n": n})
        cursor = issue["end"]
    if cursor < len(text):
        out.append({"text": text[cursor:], "n": 0})
    return out


def get_result(db: Session, user_id: int, sub_id: int) -> Optional[dict]:
    sub = db.scalar(
        select(TextSubmission).where(
            TextSubmission.id == sub_id, TextSubmission.user_id == user_id,
            TextSubmission.kind == KIND,
        )
    )
    if sub is None:
        return None
    data = _load(sub.result)
    issues = data.get("issues", [])
    for issue in issues:
        issue["cat_name"] = _cat_name(issue.get("category", ""))
    parts_raw = data.get("parts", {})
    parts = [
        {"key": k, "name": n, "tamil": t, "value": int(round(float(parts_raw.get(k, 0))))}
        for k, n, t in PART_NAMES
    ]
    chart = bar_chart_svg([p["name"] for p in parts], [p["value"] for p in parts], "Score parts (0-100)")
    avg = db.scalar(
        select(func.avg(TextSubmission.score)).where(
            TextSubmission.user_id == user_id, TextSubmission.kind == KIND,
            TextSubmission.id != sub.id, TextSubmission.score.is_not(None),
        )
    )
    p_idx = prompt_index(data.get("prompt", 0))
    return {
        "sub": sub, "text": sub.text, "score": data.get("score", sub.score or 0),
        "grade": data.get("grade", ""), "grade_tamil": data.get("grade_tamil", ""),
        "parts": parts, "chart": chart, "feedback": data.get("feedback", []),
        "issues": issues, "segments": _segments(sub.text, issues),
        "corrected": data.get("corrected", sub.text), "words": data.get("words", word_count(sub.text)),
        "sentences": data.get("sentences", 0), "xp": data.get("xp", 0),
        "source": data.get("source", "rubric"), "version": data.get("version"),
        "prompt": PROMPTS[p_idx], "previous_avg": round(float(avg), 1) if avg is not None else None,
        "when": sub.created_at.strftime("%d %b %Y, %H:%M") if sub.created_at else "",
    }


def home_data(db: Session, user_id: int) -> dict:
    """Totals, best and average score, recent writings and a chart of the last scores."""
    rows = db.execute(
        select(TextSubmission).where(
            TextSubmission.user_id == user_id, TextSubmission.kind == KIND)
        .order_by(TextSubmission.created_at.desc()).limit(20)
    ).scalars().all()
    total = db.scalar(
        select(func.count(TextSubmission.id)).where(
            TextSubmission.user_id == user_id, TextSubmission.kind == KIND)
    ) or 0
    scores = [float(r.score) for r in rows if r.score is not None]
    recent = []
    for sub in rows[:8]:
        preview = sub.text if len(sub.text) <= 70 else sub.text[:67] + "..."
        recent.append({
            "id": sub.id, "preview": preview,
            "score": int(round(sub.score)) if sub.score is not None else 0,
            "words": word_count(sub.text),
            "when": sub.created_at.strftime("%d %b, %H:%M") if sub.created_at else "",
        })
    chart = ""
    last = [r for r in rows[:8] if r.score is not None][::-1]   # oldest first
    if last:
        chart = bar_chart_svg(
            [r.created_at.strftime("%d %b") if r.created_at else "" for r in last],
            [int(round(r.score)) for r in last], "Your last writing scores")
    return {
        "total": total, "recent": recent, "chart": chart,
        "best": int(round(max(scores))) if scores else 0,
        "average": int(round(sum(scores) / len(scores))) if scores else 0,
    }
