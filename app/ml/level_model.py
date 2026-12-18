"""Level prediction model: placement answers -> CEFR level (A1..C2).

Pipeline: answers -> 20 numeric features -> RandomForest -> level.
A small forest (80 trees) keeps memory low on the 512 MB Render free tier.
"""
import json

import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sqlalchemy import select

from app.constants import LEVELS
from app.ml import log, registry
from app.ml.adaptive import N_LEVELS, estimate, level_from_theta
from app.models.learning import Interaction, PlacementSession

MODEL_NAME = "level"
MIN_SESSIONS = 60  # do not train on fewer sessions than this
REAL_WEIGHT = 2.0  # real learners count double, synthetic rows count 1

FEATURE_NAMES = []
for _lv in LEVELS:
    FEATURE_NAMES += [f"acc_{_lv}", f"asked_{_lv}"]
FEATURE_NAMES += [
    "overall_accuracy",
    "questions_asked",
    "avg_seconds",
    "highest_correct",
    "highest_passed",
    "weighted_score",
    "theta",
    "theta_sd",
]


def build_features(rows):
    """rows: list of (level_idx, correct, seconds) for ONE placement session."""
    asked = [0] * N_LEVELS
    right = [0] * N_LEVELS
    times = []
    answers = []
    for lvl, ok, secs in rows:
        lvl = int(lvl)
        asked[lvl] += 1
        right[lvl] += 1 if ok else 0
        times.append(min(float(secs or 0.0), 90.0))
        answers.append((lvl, bool(ok)))

    feats = []
    for lv in range(N_LEVELS):
        # smoothed accuracy: levels never asked stay near 0.5 instead of 0 or 1
        feats.append((right[lv] + 0.5) / (asked[lv] + 1.0))
        feats.append(float(asked[lv]))

    total = len(rows)
    accuracy = sum(right) / total if total else 0.0
    avg_secs = sum(times) / len(times) if times else 0.0
    highest_correct = max([lv for lv in range(N_LEVELS) if right[lv] > 0], default=-1) + 1
    highest_passed = (
        max(
            [lv for lv in range(N_LEVELS) if asked[lv] >= 2 and right[lv] / asked[lv] >= 0.6],
            default=-1,
        )
        + 1
    )
    weight_total = sum((lv + 1) * asked[lv] for lv in range(N_LEVELS))
    weight_right = sum((lv + 1) * right[lv] for lv in range(N_LEVELS))
    weighted = weight_right / weight_total if weight_total else 0.0
    theta, sd = estimate(answers)

    feats += [
        accuracy,
        float(total),
        avg_secs,
        float(highest_correct),
        float(highest_passed),
        weighted,
        theta,
        sd,
    ]
    return feats


def load_training_data(db):
    """Load every placement session (synthetic + real) as (features, label, weight).

    Real sessions are labelled with the final level they received. Later phases refine
    those labels with the learner's practice results.
    Returns X, y, w and the number of real sessions.
    """
    real_labels = {}
    finished = db.execute(
        select(PlacementSession.id, PlacementSession.final_level)
        .where(PlacementSession.status == "finished")
        .where(PlacementSession.final_level.is_not(None))
    ).all()
    for session_id, level in finished:
        if level in LEVELS:
            real_labels[f"ps-{session_id}"] = LEVELS.index(level)

    stmt = (
        select(
            Interaction.session_ref,
            Interaction.level,
            Interaction.correct,
            Interaction.time_taken,
            Interaction.user_level,
            Interaction.is_synthetic,
        )
        .where(Interaction.kind == "placement")
        .where(Interaction.session_ref.is_not(None))
        .order_by(Interaction.session_ref, Interaction.id)
    )
    groups = {}
    synthetic_labels = {}
    for ref, level, correct, secs, user_level, is_syn in db.execute(stmt).all():
        if level not in LEVELS:
            continue
        groups.setdefault(ref, []).append((LEVELS.index(level), bool(correct), secs))
        if is_syn and user_level in LEVELS:
            synthetic_labels[ref] = LEVELS.index(user_level)

    X, y, w = [], [], []
    n_real = 0
    for ref in sorted(groups):
        rows = groups[ref]
        if len(rows) < 5:
            continue
        if ref in synthetic_labels:
            label, weight = synthetic_labels[ref], 1.0
        elif ref in real_labels:
            label, weight = real_labels[ref], REAL_WEIGHT
            n_real += 1
        else:
            continue
        X.append(build_features(rows))
        y.append(label)
        w.append(weight)
    return X, y, w, n_real


def evaluate(model, X, y):
    """Accuracy, macro F1 and MAE (average distance in levels) on a test set."""
    pred = np.asarray(model.predict(X), dtype=int)
    y = np.asarray(y, dtype=int)
    return {
        "accuracy": float(accuracy_score(y, pred)),
        "f1": float(f1_score(y, pred, average="macro", zero_division=0)),
        "mae": float(np.mean(np.abs(pred - y))),
    }


def train_candidate(X, y, w):
    """Train one new model and score it on a held-out 25% test set."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    w = np.asarray(w, dtype=float)
    idx = np.arange(len(y))
    try:
        train_idx, test_idx = train_test_split(idx, test_size=0.25, random_state=42, stratify=y)
    except ValueError:  # a class with a single member cannot be stratified
        train_idx, test_idx = train_test_split(idx, test_size=0.25, random_state=42)

    clf = RandomForestClassifier(
        n_estimators=80,
        max_depth=9,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=42,
        n_jobs=1,
    )
    clf.fit(X[train_idx], y[train_idx], sample_weight=w[train_idx])
    metrics = evaluate(clf, X[test_idx], y[test_idx])
    return {
        "model": clf,
        "metrics": metrics,
        "X_test": X[test_idx],
        "y_test": y[test_idx],
        "n_train": int(len(train_idx)),
        "n_test": int(len(test_idx)),
    }


def _top_features(clf, count=5):
    pairs = sorted(zip(FEATURE_NAMES, clf.feature_importances_), key=lambda p: -p[1])
    return ", ".join(f"{name} {value:.2f}" for name, value in pairs[:count])


def run_level_training(db, reason="manual", force_accept=False):
    """Train a new level model and replace the active one ONLY if it is better.

    The old model is scored on the SAME held-out test set as the new one, so the
    comparison is fair. Every attempt is saved in model_versions with its decision.
    """
    X, y, w, n_real = load_training_data(db)
    if len(y) < MIN_SESSIONS:
        log(f"Level model: only {len(y)} sessions found, need {MIN_SESSIONS} - training skipped")
        return {"status": "skipped", "sessions": len(y)}

    cand = train_candidate(X, y, w)
    new = cand["metrics"]
    active_version, active_bundle = registry.get_bundle(db, MODEL_NAME)

    old = None
    if active_bundle is not None:
        try:
            old = evaluate(active_bundle["model"], cand["X_test"], cand["y_test"])
        except Exception as exc:  # old model has a different feature layout
            log(f"Active level model is not comparable: {exc!r}")

    if active_bundle is None:
        accepted, why = True, "first model, nothing to compare with"
    elif force_accept:
        accepted, why = True, "replacement was forced"
    elif old is None:
        accepted, why = True, "active model could not be scored on the new test set"
    else:
        better = new["f1"] > old["f1"] + 0.001 or (
            abs(new["f1"] - old["f1"]) <= 0.001 and new["mae"] <= old["mae"]
        )
        accepted = better
        why = (
            f"new F1 {new['f1']:.3f} / MAE {new['mae']:.3f} vs active v{active_version} "
            f"F1 {old['f1']:.3f} / MAE {old['mae']:.3f}"
        )

    n_syn = len(y) - n_real
    notes = (
        f"{reason}: trained on {n_syn} synthetic + {n_real} real sessions. "
        f"Decision: {'accepted' if accepted else 'rejected'} ({why}). "
        f"Top features: {_top_features(cand['model'])}."
    )

    blob = None
    if accepted:
        blob = registry.dump_bundle(
            {
                "model": cand["model"],
                "feature_names": FEATURE_NAMES,
                "levels": LEVELS,
                "sklearn": sklearn.__version__,
            }
        )
    row = registry.save_version(
        db,
        MODEL_NAME,
        blob=blob,
        status="accepted" if accepted else "rejected",
        accuracy=new["accuracy"],
        f1=new["f1"],
        mae=new["mae"],
        train_rows=cand["n_train"],
        test_rows=cand["n_test"],
        real_rows=n_real,
        notes=notes,
        activate=accepted,
    )
    log(
        f"Level model v{row.version} {'accepted' if accepted else 'rejected'}: "
        f"accuracy {new['accuracy']:.3f}, F1 {new['f1']:.3f}, MAE {new['mae']:.3f} "
        f"(train {cand['n_train']}, test {cand['n_test']})"
    )
    return {
        "status": "accepted" if accepted else "rejected",
        "version": row.version,
        "metrics": new,
        "notes": notes,
    }


def predict_placement(db, rows):
    """Predict the learner's level from one finished placement session.

    rows: list of (level_idx, correct, seconds).
    Returns a dict with the final level, the rule-based level, ML confidence and probabilities.
    """
    answers = [(int(lvl), bool(ok)) for lvl, ok, _ in rows]
    theta, sd = estimate(answers)
    rule_idx = level_from_theta(theta)
    result = {
        "theta": round(float(theta), 3),
        "sd": round(float(sd), 3),
        "rule_idx": rule_idx,
        "rule_level": LEVELS[rule_idx],
        "ml_idx": None,
        "ml_level": None,
        "confidence": None,
        "probabilities": {},
        "model_version": None,
    }
    final_idx = rule_idx

    version, bundle = registry.get_bundle(db, MODEL_NAME)
    if bundle is not None and rows:
        model = bundle["model"]
        if getattr(model, "n_features_in_", None) == len(FEATURE_NAMES):
            feats = np.asarray([build_features(rows)], dtype=float)
            proba = model.predict_proba(feats)[0]
            classes = [int(c) for c in model.classes_]
            best = int(np.argmax(proba))
            ml_idx = classes[best]
            result["ml_idx"] = ml_idx
            result["ml_level"] = LEVELS[ml_idx]
            result["confidence"] = round(float(proba[best]), 3)
            result["probabilities"] = {
                LEVELS[c]: round(float(p), 3) for c, p in zip(classes, proba)
            }
            result["model_version"] = version
            # Safety net: the ML level may differ from the rule level by one step at most.
            if abs(ml_idx - rule_idx) > 1:
                final_idx = rule_idx + (1 if ml_idx > rule_idx else -1)
            else:
                final_idx = ml_idx

    result["level_idx"] = final_idx
    result["level"] = LEVELS[final_idx]
    result["probabilities_json"] = json.dumps(result["probabilities"])
    return result
