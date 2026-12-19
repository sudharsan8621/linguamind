"""Grammar error classifier: TF-IDF (words + characters) -> Logistic Regression.

It predicts which kind of mistake a sentence most likely contains
(ok / tense / article / subject_verb / preposition / spelling).
The rule engine finds exact spots; this model adds a second opinion that can
generalise to sentences the rules do not cover.
Trained on synthetic sentences plus real learner sentences (weighted x2).
A new model replaces the active one ONLY if it scores better on the same test set.
"""
import re
from typing import Dict, List

import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ml import grammar_data, grammar_rules, log, registry
from app.models.writing import TextSubmission

MODEL_NAME = "grammar"
REAL_WEIGHT = 2.0          # real learner rows count double
MAX_REAL_TEXTS = 400       # newest submissions used per training run
MAX_SENTENCES = 20

_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def split_sentences(text: str) -> List[str]:
    parts = [p.strip() for p in _SPLIT.split(text or "")]
    return [p for p in parts if len(p) >= 3][:MAX_SENTENCES]


def _real_samples(db: Session) -> List[grammar_data.Sample]:
    """Real learner sentences. Weak labels come from the rule engine, so the model
    learns to generalise the rules to real-world wording."""
    rows = db.execute(
        select(TextSubmission.text)
        .where(TextSubmission.kind == "grammar", TextSubmission.is_synthetic.is_(False))
        .order_by(TextSubmission.created_at.desc())
        .limit(MAX_REAL_TEXTS)
    ).scalars().all()
    out: List[grammar_data.Sample] = []
    for text in rows:
        for sentence in split_sentences(text):
            try:
                label = grammar_rules.main_category(grammar_rules.check_text(sentence))
            except Exception:
                continue
            out.append(grammar_data.Sample(sentence, label, False))
    return out


def _build_pipeline() -> Pipeline:
    # Word n-grams catch grammar patterns ("a apple", "she go"); character n-grams catch spelling slips.
    features = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 3), token_pattern=r"(?u)\b\w+\b",
                                 sublinear_tf=True, max_features=20000)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4),
                                 sublinear_tf=True, max_features=20000)),
    ])
    clf = LogisticRegression(C=5.0, max_iter=400, class_weight="balanced")
    return Pipeline([("features", features), ("clf", clf)])


def evaluate(pipe, texts, labels) -> Dict[str, float]:
    pred = pipe.predict(texts)
    return {
        "accuracy": float(accuracy_score(labels, pred)),
        "f1": float(f1_score(labels, pred, average="macro", zero_division=0)),
    }


def _save(db: Session, **kw):
    """Save a model_versions row. Grammar has no MAE; fall back to 0.0 if the column is not nullable."""
    try:
        return registry.save_version(db, MODEL_NAME, **kw)
    except Exception:
        db.rollback()
        kw["mae"] = 0.0
        return registry.save_version(db, MODEL_NAME, **kw)


def run_grammar_training(db: Session, reason: str = "manual", force_accept: bool = False) -> dict:
    samples = grammar_data.generate() + _real_samples(db)
    real_rows = sum(1 for s in samples if not s.is_synthetic)
    texts = [s.text for s in samples]
    labels = [s.label for s in samples]
    weights = np.array([1.0 if s.is_synthetic else REAL_WEIGHT for s in samples])

    if len(texts) < 60 or len(set(labels)) < 2:
        log(f"Grammar training skipped ({reason}): not enough rows ({len(texts)}).")
        return {"status": "skipped", "notes": "not enough rows"}

    # Hold out 25% for testing; the old and new model are compared on this SAME test set.
    idx = np.arange(len(texts))
    try:
        tr, te = train_test_split(idx, test_size=0.25, random_state=42, stratify=labels)
    except ValueError:
        tr, te = train_test_split(idx, test_size=0.25, random_state=42)
    x_train = [texts[i] for i in tr]
    y_train = [labels[i] for i in tr]
    x_test = [texts[i] for i in te]
    y_test = [labels[i] for i in te]

    pipe = _build_pipeline()
    pipe.fit(x_train, y_train, clf__sample_weight=weights[tr])
    new = evaluate(pipe, x_test, y_test)

    old = None
    old_version = None
    try:
        old_version, bundle = registry.get_bundle(db, MODEL_NAME)
        if bundle and "pipeline" in bundle:
            old = evaluate(bundle["pipeline"], x_test, y_test)
    except Exception:
        old = None

    if old is None or force_accept:
        accepted = True
        decision = "first model" if old is None else "forced accept"
    elif new["f1"] > old["f1"] + 0.001:
        accepted, decision = True, f"better F1 ({new['f1']:.3f} vs {old['f1']:.3f})"
    elif abs(new["f1"] - old["f1"]) <= 0.001 and new["accuracy"] >= old["accuracy"]:
        accepted, decision = True, "same F1, accuracy not lower"
    else:
        accepted, decision = False, f"not better (new F1 {new['f1']:.3f} vs old {old['f1']:.3f})"

    notes = f"{reason}: {decision}; synthetic {len(samples) - real_rows}, real {real_rows}"
    blob = None
    if accepted:
        blob = registry.dump_bundle({
            "pipeline": pipe,
            "classes": [str(c) for c in pipe.classes_],
            "sklearn": sklearn.__version__,
        })
    saved = _save(
        db, blob=blob, status="accepted" if accepted else "rejected",
        accuracy=new["accuracy"], f1=new["f1"], mae=None,
        train_rows=len(tr), test_rows=len(te), real_rows=real_rows,
        notes=notes, activate=accepted,
    )
    version = getattr(saved, "version", saved)
    status = "accepted" if accepted else "rejected"
    log(f"Grammar model {status} (v{version}): acc {new['accuracy']:.3f}, F1 {new['f1']:.3f} - {notes}")
    return {
        "status": status, "version": version, "accuracy": new["accuracy"],
        "f1": new["f1"], "mae": None, "notes": notes,
    }


def predict_text(db: Session, text: str) -> List[dict]:
    """Per-sentence prediction from the active model. Returns [] if no model is available."""
    try:
        version, bundle = registry.get_bundle(db, MODEL_NAME)
        if not bundle or "pipeline" not in bundle:
            return []
        sentences = split_sentences(text)
        if not sentences:
            return []
        pipe = bundle["pipeline"]
        probs = pipe.predict_proba(sentences)
        classes = list(pipe.classes_)
        out = []
        for sentence, row in zip(sentences, probs):
            i = int(np.argmax(row))
            out.append({
                "sentence": sentence, "label": str(classes[i]),
                "confidence": float(row[i]), "version": version,
            })
        return out
    except Exception as exc:
        log(f"Grammar prediction failed: {exc}")
        return []
