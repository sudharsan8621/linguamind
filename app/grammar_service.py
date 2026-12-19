"""Grammar Checker service: validate text, run rules + ML classifier, save the result."""
import json
import re
from datetime import datetime
from typing import Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.charts import bar_chart_svg
from app.ml import grammar_model, grammar_rules, log
from app.models.learning import Interaction
from app.models.user import User
from app.models.writing import TextSubmission

KIND = "grammar"
DAILY_XP_CHECKS = 10      # only the first 10 checks of a day give XP (stops XP farming)
ML_MIN_CONFIDENCE = 0.6   # show the model's second opinion only when it is fairly sure
MAX_INTERACTIONS = 10


def validate(text: str) -> Tuple[str, Optional[str]]:
    """Clean the text and return (clean_text, error_message or None)."""
    t = (text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "").strip()
    if len(t) < 3 or not re.search(r"[A-Za-z]", t):
        return t, "Please write at least one English sentence."
    if len(t) > grammar_rules.MAX_TEXT:
        return t, f"Your text is too long. Please use at most {grammar_rules.MAX_TEXT} characters."
    return t, None


def _load(raw: Optional[str]) -> dict:
    try:
        data = json.loads(raw or "{}")
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _category_names(key: str):
    info = grammar_rules.CATEGORY_INFO.get(key)
    return (info[0], info[1]) if info else (key, "")


def check_and_save(db: Session, user: User, text: str) -> TextSubmission:
    """Run the rule engine and the ML classifier, store the result, give XP, log mistakes."""
    raw_issues = grammar_rules.check_text(text)
    issues = sorted(
        (dict(i) for i in raw_issues if 0 <= i["start"] < i["end"] <= len(text)),
        key=lambda i: i["start"],
    )
    corrected = grammar_rules.apply_fixes(text, issues) if issues else text
    counts = grammar_rules.count_by_category(issues)
    label = grammar_rules.main_category(issues)

    # ML second opinion: flag sentences the rules did not touch but the model finds suspicious
    ml_rows, version = [], None
    for item in grammar_model.predict_text(db, text):
        version = item["version"]
        pos = text.find(item["sentence"])
        end = pos + len(item["sentence"])
        covered = pos >= 0 and any(i["start"] < end and i["end"] > pos for i in issues)
        flag = (item["label"] != "ok" and item["label"] in grammar_rules.CATEGORY_INFO
                and item["confidence"] >= ML_MIN_CONFIDENCE and not covered)
        if flag:
            name, tamil = _category_names(item["label"])
            ml_rows.append({
                "sentence": item["sentence"], "label": item["label"], "name": name,
                "tamil": tamil, "confidence": round(item["confidence"] * 100),
            })

    # XP: 10 for a clean text, 5 otherwise, only for the first checks of the day
    day_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today = db.scalar(
        select(func.count(TextSubmission.id)).where(
            TextSubmission.user_id == user.id, TextSubmission.kind == KIND,
            TextSubmission.created_at >= day_start,
        )
    ) or 0
    xp = 0
    if today < DAILY_XP_CHECKS:
        xp = 10 if not issues else 5

    result = {"issues": issues, "corrected": corrected, "counts": counts, "ml": ml_rows, "xp": xp}
    sub = TextSubmission(
        user_id=user.id, kind=KIND, text=text, label=label, score=None,
        result=json.dumps(result, ensure_ascii=False), model_version=version,
        is_synthetic=False, created_at=datetime.utcnow(),
    )
    db.add(sub)
    if xp:
        user.xp = (user.xp or 0) + xp
    db.flush()

    # Every found mistake becomes a training/tracking row (kept safe: a failure here must not lose the result)
    level = str(getattr(user, "level", None) or "A1")[:2]
    try:
        with db.begin_nested():
            for issue in issues[:MAX_INTERACTIONS]:
                db.add(Interaction(
                    user_id=user.id, session_ref=f"grammar-{sub.id}", kind=KIND,
                    question_id=None, level=level, topic=issue.get("topic") or "spelling",
                    chosen="", correct=False, time_taken=0.0, user_level=level,
                    is_synthetic=False,
                ))
            db.flush()
    except Exception as exc:
        log(f"Grammar interactions not saved: {exc}")
    db.commit()
    return sub


def _segments(text: str, issues: list) -> list:
    """Split the text into plain parts and marked (wrong) parts for highlighting."""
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
    counts = data.get("counts", {})
    cats = []
    for key, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        name, tamil = _category_names(key)
        cats.append({"key": key, "name": name, "tamil": tamil, "count": n})
    chart = ""
    if cats:
        chart = bar_chart_svg([c["name"] for c in cats], [c["count"] for c in cats], "Mistakes by type")
    for issue in issues:
        issue["cat_name"] = _category_names(issue.get("category", ""))[0]
    return {
        "sub": sub, "text": sub.text, "issues": issues, "corrected": data.get("corrected", sub.text),
        "segments": _segments(sub.text, issues), "cats": cats, "chart": chart,
        "ml": data.get("ml", []), "xp": data.get("xp", 0),
        "when": sub.created_at.strftime("%d %b %Y, %H:%M") if sub.created_at else "",
    }


def home_data(db: Session, user_id: int) -> dict:
    """Recent checks, totals and a chart of the learner's most common mistake types."""
    total = db.scalar(
        select(func.count(TextSubmission.id)).where(
            TextSubmission.user_id == user_id, TextSubmission.kind == KIND)
    ) or 0
    rows = db.execute(
        select(TextSubmission).where(
            TextSubmission.user_id == user_id, TextSubmission.kind == KIND)
        .order_by(TextSubmission.created_at.desc()).limit(30)
    ).scalars().all()
    recent, totals, mistakes = [], {}, 0
    for sub in rows:
        data = _load(sub.result)
        n = len(data.get("issues", []))
        mistakes += n
        for key, c in data.get("counts", {}).items():
            totals[key] = totals.get(key, 0) + c
        if len(recent) < 8:
            name, tamil = _category_names(sub.label) if sub.label != "ok" else ("No mistakes", "பிழை இல்லை")
            preview = sub.text if len(sub.text) <= 70 else sub.text[:67] + "..."
            recent.append({
                "id": sub.id, "preview": preview, "issues": n, "label": sub.label,
                "name": name, "tamil": tamil,
                "when": sub.created_at.strftime("%d %b, %H:%M") if sub.created_at else "",
            })
    chart = ""
    if totals:
        ordered = sorted(totals.items(), key=lambda kv: -kv[1])
        chart = bar_chart_svg(
            [_category_names(k)[0] for k, _ in ordered], [v for _, v in ordered],
            "Your common mistakes (last 30 checks)")
    return {"recent": recent, "total": total, "mistakes": mistakes, "chart": chart}
