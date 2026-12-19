"""Writing score model (runs fully inside the project, no external AI).

Steps:
1. Turn a text into numeric features (length, vocabulary range, sentence variety, grammar errors).
2. A transparent rubric turns features into a 0-100 score (grammar, vocabulary, variety, length).
3. A GradientBoostingRegressor learns the rubric from synthetic texts (flagged synthetic)
   plus real learner texts (weighted x2), so the score stays smooth and consistent.
A new model replaces the active one ONLY if its MAE on the same test set is not worse.
"""
import math
import random
import re
from typing import Dict, List, Optional

import numpy as np
import sklearn
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ml import grammar_data, grammar_rules, log, registry
from app.models.writing import TextSubmission

MODEL_NAME = "writing"
REAL_WEIGHT = 2.0          # real learner rows count double
SYN_TEXTS = 450            # synthetic texts per training run
MAX_REAL_TEXTS = 300
TARGET_WORDS = 100         # a full-length answer

FEATURE_NAMES = [
    "words", "sentences", "avg_sentence_len", "std_sentence_len", "ttr", "root_ttr",
    "long_word_ratio", "avg_word_len", "starter_ratio", "connectors",
    "errors_per_100w", "errors_per_sentence",
]

CONNECTORS = {
    "and", "but", "because", "however", "also", "so", "then", "although", "while", "when",
    "if", "after", "before", "finally", "first", "next", "therefore", "moreover", "since",
    "though", "besides", "later", "or",
}
CONNECT_STARTS = ["Also,", "However,", "Then,", "After that,", "Because of this,"]
_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def _words(text: str) -> List[str]:
    return re.findall(r"[A-Za-z']+", (text or "").lower())


def _sentences(text: str) -> List[str]:
    parts = [p.strip() for p in _SPLIT.split(text or "")]
    return [p for p in parts if _words(p)]


def _clip(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


# ---------------- features and rubric ----------------
def extract(text: str, issues: list) -> List[float]:
    words = _words(text)
    sents = _sentences(text)
    n = len(words)
    ns = max(1, len(sents))
    lens = [len(_words(s)) for s in sents] or [0]
    unique = len(set(words))
    starters = {_words(s)[0] for s in sents if _words(s)}
    err = len(issues)
    return [
        float(n), float(ns), n / ns, float(np.std(lens)),
        unique / n if n else 0.0,
        unique / math.sqrt(n) if n else 0.0,
        sum(1 for w in words if len(w) >= 7) / n if n else 0.0,
        sum(len(w) for w in words) / n if n else 0.0,
        len(starters) / ns,
        float(sum(1 for w in words if w in CONNECTORS)),
        err / n * 100 if n else 0.0,
        err / ns,
    ]


def components(f: List[float]) -> Dict[str, float]:
    """Rubric: four parts, each 0-100."""
    n, ns, _avg, std, _ttr, rttr, long_ratio, _awl, start_ratio, conn, err100, _errs = f
    grammar = max(0.0, 100.0 - err100 * 8.0)
    vocab = 70.0 * _clip((rttr - 2.5) / 3.5) + 30.0 * _clip(long_ratio / 0.2)
    # few sentences cannot show much variety, so scale it down
    factor = min(1.0, 0.4 + 0.15 * ns)
    variety = (40.0 * start_ratio + 30.0 * _clip(std / 6.0) + 30.0 * _clip(conn / 3.0)) * factor
    length = 100.0 * _clip(n / TARGET_WORDS)
    return {
        "grammar": round(grammar, 1), "vocabulary": round(vocab, 1),
        "variety": round(variety, 1), "length": round(length, 1),
    }


def rubric_overall(f: List[float]) -> float:
    c = components(f)
    return 0.40 * c["grammar"] + 0.25 * c["vocabulary"] + 0.20 * c["variety"] + 0.15 * c["length"]


def grade(score: float):
    """(English, Tamil) label for an overall score."""
    if score >= 85:
        return "Excellent", "மிக அருமை"
    if score >= 70:
        return "Good", "நன்று"
    if score >= 50:
        return "Fair", "பரவாயில்லை"
    return "Keep practising", "தொடர்ந்து பயிற்சி செய்யுங்கள்"


# ---------------- synthetic data ----------------
def _synthetic_texts(count: int, seed: int = 11) -> List[str]:
    """Short paragraphs with a random share of injected errors, repeated sentences and connectors."""
    rnd = random.Random(seed)
    good = grammar_data.GENERATORS["ok"]
    bad = [f for k in ("tense", "subject_verb", "article", "preposition", "spelling")
           for f in grammar_data.GENERATORS[k]]
    out = []
    for _ in range(count):
        size = rnd.choice([1, 2, 3, 4, 5, 6, 8, 10, 12, 14])
        err_rate = rnd.choice([0, 0, 0.1, 0.2, 0.35, 0.5, 0.7])
        repeat = rnd.random() < 0.2
        sents: List[str] = []
        for i in range(size):
            if repeat and sents and rnd.random() < 0.6:
                sents.append(rnd.choice(sents))
                continue
            funcs = bad if rnd.random() < err_rate else good
            try:
                s = rnd.choice(funcs)(rnd)
            except Exception:
                continue
            if i > 0 and rnd.random() < 0.3:
                head = s if s.startswith("I ") else s[:1].lower() + s[1:]
                s = rnd.choice(CONNECT_STARTS) + " " + head
            sents.append(s)
        if sents:
            out.append(" ".join(sents))
    return out


def _real_texts(db: Session) -> List[str]:
    rows = db.execute(
        select(TextSubmission.text)
        .where(TextSubmission.kind == "writing", TextSubmission.is_synthetic.is_(False))
        .order_by(TextSubmission.created_at.desc())
        .limit(MAX_REAL_TEXTS)
    ).scalars().all()
    return [t for t in rows if t and len(_words(t)) >= 3]


def _issues(text: str) -> list:
    try:
        return grammar_rules.check_text(text)
    except Exception:
        return []


def _save(db: Session, **kw):
    """Save a model_versions row; if a metric column is not nullable, retry with 0.0."""
    try:
        return registry.save_version(db, MODEL_NAME, **kw)
    except Exception:
        db.rollback()
        for key in ("accuracy", "f1", "mae"):
            if kw.get(key) is None:
                kw[key] = 0.0
        return registry.save_version(db, MODEL_NAME, **kw)


def _metrics(model, x, y) -> Dict[str, float]:
    pred = np.clip(model.predict(x), 0, 100)
    err = np.abs(pred - y)
    return {"mae": float(mean_absolute_error(y, pred)), "within10": float(np.mean(err <= 10))}


def run_writing_training(db: Session, reason: str = "manual", force_accept: bool = False) -> dict:
    syn = _synthetic_texts(SYN_TEXTS)
    real = _real_texts(db)
    rnd = np.random.RandomState(5)

    x_rows, y_rows, w_rows = [], [], []
    for text in syn:
        f = extract(text, _issues(text))
        # small noise so the model learns a smooth score, not a lookup table
        y_rows.append(float(np.clip(rubric_overall(f) + rnd.normal(0, 2.0), 0, 100)))
        x_rows.append(f)
        w_rows.append(1.0)
    for text in real:
        f = extract(text, _issues(text))
        y_rows.append(rubric_overall(f))
        x_rows.append(f)
        w_rows.append(REAL_WEIGHT)

    if len(x_rows) < 60:
        log(f"Writing training skipped ({reason}): not enough rows ({len(x_rows)}).")
        return {"status": "skipped", "notes": "not enough rows"}

    x = np.array(x_rows, dtype=float)
    y = np.array(y_rows, dtype=float)
    w = np.array(w_rows, dtype=float)
    # Hold out 25% for testing; old and new model are compared on this SAME test set.
    idx = np.arange(len(x))
    tr, te = train_test_split(idx, test_size=0.25, random_state=42)

    model = GradientBoostingRegressor(n_estimators=80, max_depth=3, learning_rate=0.1, random_state=42)
    model.fit(x[tr], y[tr], sample_weight=w[tr])
    new = _metrics(model, x[te], y[te])

    old = None
    try:
        _v, bundle = registry.get_bundle(db, MODEL_NAME)
        if bundle and "model" in bundle and bundle.get("features") == FEATURE_NAMES:
            old = _metrics(bundle["model"], x[te], y[te])
    except Exception:
        old = None

    if old is None or force_accept:
        accepted = True
        decision = "first model" if old is None else "forced accept"
    elif new["mae"] < old["mae"] - 0.01:
        accepted, decision = True, f"lower MAE ({new['mae']:.2f} vs {old['mae']:.2f})"
    elif abs(new["mae"] - old["mae"]) <= 0.01:
        accepted, decision = True, "same MAE"
    else:
        accepted, decision = False, f"not better (new MAE {new['mae']:.2f} vs old {old['mae']:.2f})"

    notes = f"{reason}: {decision}; synthetic {len(syn)}, real {len(real)}"
    blob = None
    if accepted:
        blob = registry.dump_bundle({
            "model": model, "features": FEATURE_NAMES, "sklearn": sklearn.__version__,
        })
    saved = _save(
        db, blob=blob, status="accepted" if accepted else "rejected",
        accuracy=new["within10"],      # share of test texts scored within 10 points
        f1=None, mae=new["mae"],
        train_rows=len(tr), test_rows=len(te), real_rows=len(real),
        notes=notes, activate=accepted,
    )
    version = getattr(saved, "version", saved)
    status = "accepted" if accepted else "rejected"
    log(f"Writing model {status} (v{version}): MAE {new['mae']:.2f}, within-10 {new['within10']:.2f} - {notes}")
    return {
        "status": status, "version": version, "accuracy": new["within10"],
        "f1": None, "mae": new["mae"], "notes": notes,
    }


# ---------------- scoring a learner text ----------------
def _feedback(f: List[float], comp: Dict[str, float], issue_count: int) -> List[dict]:
    words = int(f[0])
    out = []
    if issue_count == 0:
        out.append({"good": True, "text": "No grammar mistakes found. Well done!",
                    "tamil": "இலக்கணப் பிழைகள் இல்லை. சிறப்பு!"})
    else:
        out.append({"good": False,
                    "text": f"I found {issue_count} possible grammar mistake(s). Fix them first - the Grammar Checker shows how.",
                    "tamil": f"{issue_count} இலக்கணப் பிழைகள் இருக்கலாம். முதலில் அவற்றைச் சரி செய்யுங்கள்."})
    if comp["vocabulary"] >= 50:
        out.append({"good": True, "text": "Good range of words.", "tamil": "நல்ல சொல் வளம்."})
    else:
        out.append({"good": False,
                    "text": "Try different words instead of repeating the same ones, and add a few longer words.",
                    "tamil": "ஒரே சொற்களை திரும்பத் திரும்ப எழுதாமல் புதிய சொற்களைப் பயன்படுத்துங்கள்."})
    if comp["variety"] >= 50:
        out.append({"good": True, "text": "Nice mix of sentences.", "tamil": "வாக்கியங்கள் நன்கு கலந்துள்ளன."})
    else:
        out.append({"good": False,
                    "text": "Mix short and long sentences and start them in different ways. Use words like because, but, however.",
                    "tamil": "குறுகிய, நீண்ட வாக்கியங்களைக் கலந்து எழுதுங்கள்; because, but, however பயன்படுத்துங்கள்."})
    if words < 40:
        out.append({"good": False, "text": f"Your text has {words} words. Write at least 40 words (aim for about 100).",
                    "tamil": f"உங்கள் எழுத்தில் {words} சொற்கள் உள்ளன. குறைந்தது 40 சொற்கள் எழுதுங்கள்."})
    elif words < TARGET_WORDS:
        out.append({"good": False, "text": f"Good start with {words} words. Try for about 100 words.",
                    "tamil": f"{words} சொற்கள் நல்ல தொடக்கம். சுமார் 100 சொற்கள் எழுத முயலுங்கள்."})
    else:
        out.append({"good": True, "text": "Good length.", "tamil": "நல்ல நீளம்."})
    return out


def score_text(db: Session, text: str, issues: Optional[list] = None) -> dict:
    """Score a text 0-100. Uses the active model; falls back to the plain rubric if none is stored."""
    if issues is None:
        issues = _issues(text)
    f = extract(text, issues)
    comp = components(f)
    overall = rubric_overall(f)
    version, source = None, "rubric"
    try:
        version, bundle = registry.get_bundle(db, MODEL_NAME)
        if bundle and "model" in bundle and bundle.get("features") == FEATURE_NAMES:
            overall = float(bundle["model"].predict(np.array([f], dtype=float))[0])
            source = "model"
    except Exception as exc:
        log(f"Writing prediction failed, using rubric: {exc}")
    overall = round(_clip(overall, 0.0, 100.0), 1)
    label, tamil = grade(overall)
    return {
        "score": overall, "grade": label, "grade_tamil": tamil, "parts": comp,
        "feedback": _feedback(f, comp, len(issues)),
        "words": int(f[0]), "sentences": int(f[1]), "issue_count": len(issues),
        "version": version, "source": source,
    }
