"""Reading difficulty classifier: TF-IDF + text features -> Logistic Regression.

It predicts the CEFR level (A1..C2) of a passage from its words and its text statistics
(sentence length, word length, long-word ratio, vocabulary variety).
Training data:
  - chunks of the passages in the database (whole text, paragraphs, sentence windows),
    labelled with the passage level, weight 1
  - chunks of passages that real learners confirmed (>= 3 attempts, >= 60% correct), weight 2
  - rule-generated synthetic paragraphs (is_synthetic=True), weight 0.5
Train/test split is done per PASSAGE so chunks of one passage never sit in both sets.
A new model replaces the active one ONLY if it scores better on the same test set.
"""
import random
import re
from typing import Dict, List, NamedTuple

import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.constants import LEVELS
from app.ml import log, registry
from app.models.content import Passage
from app.models.reading import ReadingAttempt

MODEL_NAME = "reading"
REAL_WEIGHT = 2.0          # passages confirmed by real learners count double
SYN_WEIGHT = 0.5           # synthetic text is only a helper, so it counts less
MIN_ATTEMPTS = 3           # attempts needed before a passage counts as learner-confirmed
CONFIRM_ACCURACY = 0.6
SYN_PER_LEVEL = 80

_SENT = re.compile(r"(?<=[.!?])\s+|\n+")
_WORD = re.compile(r"[A-Za-z']+")


class Row(NamedTuple):
    text: str
    label: str
    group: str
    weight: float
    is_synthetic: bool
    confirmed: bool


# ---------------- text features ----------------
def _sentences(text: str) -> List[str]:
    return [s.strip() for s in _SENT.split(text or "") if _WORD.search(s)]


def text_features(texts) -> np.ndarray:
    """Numeric difficulty features for each text (used inside the saved pipeline)."""
    rows = []
    for text in texts:
        words = [w.lower() for w in _WORD.findall(text or "")]
        n = len(words)
        ns = max(1, len(_sentences(text)))
        if n == 0:
            rows.append([0.0] * 8)
            continue
        lens = [len(w) for w in words]
        rows.append([
            float(np.log1p(n)),
            n / ns,                                          # average sentence length
            sum(lens) / n,                                   # average word length
            sum(1 for x in lens if x >= 7) / n,              # long words
            sum(1 for x in lens if x >= 10) / n,             # very long words
            len(set(words)) / n,                             # vocabulary variety
            (text or "").count(",") / ns,                    # commas per sentence
            sum(1 for w in words if w in ("which", "although", "whereas", "whom", "nevertheless")) / n * 100,
        ])
    return np.array(rows, dtype=float)


def _build_pipeline() -> Pipeline:
    # Words tell the topic/vocabulary level; the numeric block tells how long and heavy the sentences are.
    features = FeatureUnion([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, max_features=15000)),
        ("num", Pipeline([
            ("stats", FunctionTransformer(text_features, validate=False)),
            ("scale", StandardScaler()),
        ])),
    ])
    clf = LogisticRegression(C=3.0, max_iter=600, class_weight="balanced")
    return Pipeline([("features", features), ("clf", clf)])


# ---------------- training data ----------------
POOLS = {
    "A1": [
        "I eat rice for lunch.", "My mother cooks in the kitchen.", "The sun is hot today.",
        "We go to school by bus.", "He has a red bag.", "My friend likes cricket.",
        "The cat sleeps on the bed.", "I drink milk every morning.", "She is a good teacher.",
        "They play in the park.",
    ],
    "A2": [
        "Last week we visited my uncle in a small village.", "She was tired because she worked all day.",
        "I am going to buy a new shirt tomorrow.", "The shop was closed, so we walked home.",
        "He wants to learn English because it is useful.", "My sister cooked dinner while I cleaned the house.",
        "It was cold, but we played outside.", "We should drink more water every day.",
        "There were many people at the station.", "I have never seen such a big temple.",
    ],
    "B1": [
        "Although the weather was bad, we decided to continue the journey.",
        "If you practise every day, your speaking will improve quickly.",
        "She has worked in this company for almost five years.",
        "The government is planning to build a new hospital in our town.",
        "I would like to find a job that gives me more experience.",
        "Many people believe that online classes are more flexible than normal classes.",
        "He told me that he had already finished the project.",
        "Reading regularly can help you learn new words naturally.",
        "The manager explained why the schedule had changed.",
        "Despite the high price, the tickets were sold out within an hour.",
    ],
    "B2": [
        "The rapid growth of cities has put considerable pressure on public transport.",
        "Had she known about the delay, she would have chosen a different route.",
        "Critics argue that the new policy will benefit large companies rather than ordinary workers.",
        "It is widely acknowledged that regular exercise reduces the risk of serious illness.",
        "The research, which was published last year, challenges several common assumptions.",
        "Not only did the company lose money, but it also damaged its reputation.",
        "Environmental organisations have urged governments to reduce their dependence on fossil fuels.",
        "The decision was heavily influenced by public opinion and economic uncertainty.",
        "Few people realise how much their daily habits contribute to waste.",
        "By the time the results were announced, most candidates had already left.",
    ],
    "C1": [
        "The proliferation of misinformation online has fundamentally altered how societies perceive credibility.",
        "Notwithstanding considerable investment, the initiative failed to produce tangible improvements.",
        "Scholars have long debated whether economic inequality is an inevitable consequence of technological progress.",
        "Her argument, though meticulously constructed, overlooked the cultural nuances that shaped the debate.",
        "The ramifications of the policy extended well beyond the immediate financial implications.",
        "Such an approach presupposes a level of institutional trust that is increasingly scarce.",
        "Only through sustained collaboration can these entrenched disparities be meaningfully addressed.",
        "The novel's ambiguity invites interpretations that are at once compelling and mutually incompatible.",
        "Contemporary urban planning grapples with the tension between densification and preservation.",
        "The committee deemed the proposal commendable in ambition yet deficient in methodological rigour.",
    ],
    "C2": [
        "The inexorable erosion of public discourse has rendered nuanced deliberation almost anachronistic.",
        "Ostensibly altruistic, the philanthropist's endeavours were, in truth, inextricably bound to reputational self-interest.",
        "One cannot but marvel at the sheer audacity with which the treatise dismantles centuries of received wisdom.",
        "The juxtaposition of ephemeral pleasures and enduring obligation permeates the playwright's oeuvre.",
        "Were it not for the tenacity of a handful of dissenters, the legislation would have passed unexamined.",
        "Epistemological humility, so conspicuously absent from the debate, remains the cornerstone of genuine inquiry.",
        "The dichotomy between autonomy and solidarity, however seductive, collapses under rigorous scrutiny.",
        "Her prose, at once austere and sumptuous, resists any facile categorisation.",
        "The ramifications of such cavalier disregard for precedent are, in all likelihood, irreversible.",
        "A paradigm so deeply entrenched is seldom dislodged by evidence alone; it yields only to generational change.",
    ],
}


def synthetic_rows(seed: int = 3) -> List[Row]:
    """Short synthetic paragraphs: 2-5 random sentences from a level's pool (flagged synthetic)."""
    rnd = random.Random(seed)
    out: List[Row] = []
    for level, pool in POOLS.items():
        seen = set()
        tries = 0
        while len(seen) < SYN_PER_LEVEL and tries < SYN_PER_LEVEL * 20:
            tries += 1
            seen.add(" ".join(rnd.sample(pool, rnd.randint(2, 5))))
        for i, text in enumerate(sorted(seen)):
            out.append(Row(text, level, f"syn-{level}-{i}", SYN_WEIGHT, True, False))
    return out


def _chunks(body: str) -> List[str]:
    """Whole passage, each paragraph, and sliding 3-sentence windows."""
    out = [body]
    paragraphs = [p.strip() for p in (body or "").split("\n\n") if p.strip()]
    if len(paragraphs) > 1:
        out.extend(paragraphs)
    sents = _sentences(body)
    for i in range(0, max(1, len(sents) - 2), 2):
        window = " ".join(sents[i:i + 3])
        if window:
            out.append(window)
    return [c for c in dict.fromkeys(out) if len(_WORD.findall(c)) >= 5]


def _confirmed_ids(db: Session) -> set:
    """Passages that real learners read and answered well."""
    try:
        rows = db.execute(
            select(
                ReadingAttempt.passage_id, func.count(ReadingAttempt.id),
                func.sum(ReadingAttempt.correct_count), func.sum(ReadingAttempt.total),
            ).group_by(ReadingAttempt.passage_id)
        ).all()
    except Exception:
        db.rollback()
        return set()
    ok = set()
    for pid, attempts, correct, total in rows:
        if attempts >= MIN_ATTEMPTS and total and (correct or 0) / total >= CONFIRM_ACCURACY:
            ok.add(pid)
    return ok


def _passage_rows(db: Session) -> List[Row]:
    confirmed = _confirmed_ids(db)
    passages = db.execute(select(Passage).where(Passage.is_active.is_(True))).scalars().all()
    out: List[Row] = []
    for p in passages:
        if p.level not in LEVELS or not p.body:
            continue
        is_real = p.id in confirmed
        for chunk in _chunks(p.body):
            out.append(Row(chunk, p.level, f"p-{p.id}", REAL_WEIGHT if is_real else 1.0, False, is_real))
    return out


# ---------------- evaluation and training ----------------
def evaluate(pipe, texts, labels) -> Dict[str, float]:
    pred = pipe.predict(texts)
    idx = {lv: i for i, lv in enumerate(LEVELS)}
    mae = float(np.mean([abs(idx.get(a, 0) - idx.get(b, 0)) for a, b in zip(pred, labels)]))
    return {
        "accuracy": float(accuracy_score(labels, pred)),
        "f1": float(f1_score(labels, pred, average="macro", zero_division=0)),
        "mae": mae,    # average distance in levels (0 = always right)
    }


def run_reading_training(db: Session, reason: str = "manual", force_accept: bool = False) -> dict:
    rows = _passage_rows(db) + synthetic_rows()
    real_rows = sum(1 for r in rows if r.confirmed)
    if len(rows) < 60 or len({r.label for r in rows}) < 2:
        log(f"Reading training skipped ({reason}): not enough rows ({len(rows)}).")
        return {"status": "skipped", "notes": "not enough rows"}

    # Split by group (one passage = one group) so chunks of a passage never leak into the test set.
    group_label = {}
    for r in rows:
        group_label[r.group] = r.label
    keys = sorted(group_label)
    try:
        tr_keys, te_keys = train_test_split(
            keys, test_size=0.25, random_state=42, stratify=[group_label[k] for k in keys])
    except ValueError:
        tr_keys, te_keys = train_test_split(keys, test_size=0.25, random_state=42)
    train_set, test_set = set(tr_keys), set(te_keys)
    train = [r for r in rows if r.group in train_set]
    test = [r for r in rows if r.group in test_set]
    if not train or not test or len({r.label for r in train}) < 2:
        log(f"Reading training skipped ({reason}): split too small.")
        return {"status": "skipped", "notes": "split too small"}

    x_train = [r.text for r in train]
    y_train = [r.label for r in train]
    w_train = np.array([r.weight for r in train])
    x_test = [r.text for r in test]
    y_test = [r.label for r in test]

    pipe = _build_pipeline()
    pipe.fit(x_train, y_train, clf__sample_weight=w_train)
    new = evaluate(pipe, x_test, y_test)

    old = None
    try:
        _v, bundle = registry.get_bundle(db, MODEL_NAME)
        if bundle and "pipeline" in bundle:
            old = evaluate(bundle["pipeline"], x_test, y_test)
    except Exception:
        old = None

    if old is None or force_accept:
        accepted = True
        decision = "first model" if old is None else "forced accept"
    elif new["f1"] > old["f1"] + 0.001:
        accepted, decision = True, f"better F1 ({new['f1']:.3f} vs {old['f1']:.3f})"
    elif abs(new["f1"] - old["f1"]) <= 0.001 and new["mae"] <= old["mae"]:
        accepted, decision = True, "same F1, level error not higher"
    else:
        accepted, decision = False, f"not better (new F1 {new['f1']:.3f} vs old {old['f1']:.3f})"

    syn = sum(1 for r in rows if r.is_synthetic)
    notes = f"{reason}: {decision}; synthetic {syn}, passage chunks {len(rows) - syn}, learner-confirmed {real_rows}"
    blob = None
    if accepted:
        blob = registry.dump_bundle({
            "pipeline": pipe, "classes": [str(c) for c in pipe.classes_], "sklearn": sklearn.__version__,
        })
    saved = registry.save_version(
        db, MODEL_NAME, blob=blob, status="accepted" if accepted else "rejected",
        accuracy=new["accuracy"], f1=new["f1"], mae=new["mae"],
        train_rows=len(train), test_rows=len(test), real_rows=real_rows,
        notes=notes, activate=accepted,
    )
    version = getattr(saved, "version", saved)
    status = "accepted" if accepted else "rejected"
    log(f"Reading model {status} (v{version}): acc {new['accuracy']:.3f}, F1 {new['f1']:.3f}, "
        f"level MAE {new['mae']:.2f} - {notes}")
    return {
        "status": status, "version": version, "accuracy": new["accuracy"],
        "f1": new["f1"], "mae": new["mae"], "notes": notes,
    }


# ---------------- prediction ----------------
def predict_levels(db: Session, texts: List[str]) -> List[dict]:
    """Predicted level for each text from the active model. Returns [] if no model is available."""
    try:
        version, bundle = registry.get_bundle(db, MODEL_NAME)
        if not bundle or "pipeline" not in bundle or not texts:
            return []
        pipe = bundle["pipeline"]
        probs = pipe.predict_proba(texts)
        classes = [str(c) for c in pipe.classes_]
        out = []
        for row in probs:
            i = int(np.argmax(row))
            expected = sum(float(p) * LEVELS.index(c) for p, c in zip(row, classes) if c in LEVELS)
            out.append({
                "level": classes[i], "confidence": float(row[i]),
                "expected": expected, "version": version,
            })
        return out
    except Exception as exc:
        log(f"Reading prediction failed: {exc}")
        return []


def predict_level(db: Session, text: str):
    result = predict_levels(db, [text])
    return result[0] if result else None
