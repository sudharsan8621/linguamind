"""Retrain every model (level, grammar, writing, reading) in one background run.

Each model is trained on its own database session, evaluated on a held-out test set and
replaced ONLY if the new one is better (that rule lives in each run_*_training function).
The decision, accuracy / F1 / MAE are saved in model_versions by the trainer itself;
this module only runs the trainers one by one and keeps a small status report.
"""
import gc
import logging
import threading
import time
from datetime import datetime

from sqlalchemy import func, select

from app import database
from app.ml import grammar_model, level_model, reading_model, synthetic, writing_model
from app.models.app_meta import AppMeta
from app.models.ml_model import ModelVersion

log = logging.getLogger("linguamind.retrain")

# (model name, label, trainer function)
TRAINERS = [
    (level_model.MODEL_NAME, "Level prediction", level_model.run_level_training),
    (grammar_model.MODEL_NAME, "Grammar error classifier", grammar_model.run_grammar_training),
    (writing_model.MODEL_NAME, "Writing score model", writing_model.run_writing_training),
    (reading_model.MODEL_NAME, "Reading difficulty classifier", reading_model.run_reading_training),
]

_run_lock = threading.Lock()  # only one retraining run at a time (memory is small on Render)
_state_lock = threading.Lock()
_state = {
    "state": "idle",  # idle / running / done / error
    "trigger": None,
    "started_at": None,
    "finished_at": None,
    "results": [],
    "error": None,
}


def _now_text():
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def get_state():
    with _state_lock:
        copy = dict(_state)
        copy["results"] = [dict(r) for r in _state["results"]]
        return copy


def _train_one(name, label, trainer, trigger):
    """Train one model on its own session. Never raises."""
    started = time.time()
    try:
        with database.SessionLocal() as db:
            before = db.scalar(
                select(func.max(ModelVersion.version)).where(ModelVersion.model_name == name)
            ) or 0
            try:
                trainer(db, reason=trigger, force_accept=False)
            except Exception as exc:  # noqa: BLE001 - one model failing must not stop the others
                db.rollback()
                log.exception("Retraining '%s' failed", name)
                return {"name": name, "label": label, "decision": "error",
                        "detail": type(exc).__name__, "seconds": round(time.time() - started, 1)}
            # Read the decision back from the version table (blob column is not loaded).
            row = db.execute(
                select(
                    ModelVersion.version, ModelVersion.status, ModelVersion.accuracy,
                    ModelVersion.f1, ModelVersion.mae,
                )
                .where(ModelVersion.model_name == name, ModelVersion.version > before)
                .order_by(ModelVersion.version.desc())
                .limit(1)
            ).first()
    except Exception as exc:  # noqa: BLE001
        log.exception("Retraining '%s' could not use the database", name)
        return {"name": name, "label": label, "decision": "error",
                "detail": type(exc).__name__, "seconds": round(time.time() - started, 1)}
    seconds = round(time.time() - started, 1)
    if row is None:
        return {"name": name, "label": label, "decision": "skipped",
                "detail": "no new version was saved", "seconds": seconds}
    return {
        "name": name, "label": label, "decision": row.status, "version": row.version,
        "accuracy": row.accuracy, "f1": row.f1, "mae": row.mae, "seconds": seconds,
    }


def _save_meta(trigger, results, error):
    """Keep a one-line summary in app_meta so the admin page can show it after a restart."""
    parts = []
    for r in results:
        text = f"{r['name']}:{r['decision']}"
        if r.get("version"):
            text += f" v{r['version']}"
        parts.append(text)
    info = f"{trigger} | " + (", ".join(parts) if parts else "no models") + (f" | error {error}" if error else "")
    try:
        with database.SessionLocal() as db:
            for key, value in (("last_retrain_at", _now_text()), ("last_retrain_info", info[:480])):
                row = db.get(AppMeta, key)
                if row is None:
                    db.add(AppMeta(key=key, value=value))
                else:
                    row.value = value
            db.commit()
    except Exception as exc:  # noqa: BLE001
        log.error("Could not save the retrain summary: %s", exc)


def _worker(trigger):
    error = None
    results = []
    try:
        log.info("Retraining started (%s)", trigger)
        try:
            with database.SessionLocal() as db:
                synthetic.ensure_synthetic(db)  # make sure the synthetic base data exists
        except Exception as exc:  # noqa: BLE001
            log.warning("Synthetic data step failed: %s", exc)
        for name, label, trainer in TRAINERS:
            result = _train_one(name, label, trainer, trigger)
            results.append(result)
            with _state_lock:
                _state["results"] = list(results)
            log.info("Retrain %s -> %s", name, result["decision"])
            gc.collect()  # free the old training matrices before the next model
    except Exception as exc:  # noqa: BLE001
        log.exception("Retraining run crashed")
        error = type(exc).__name__
    finally:
        failed = error is not None or all(r["decision"] == "error" for r in results) if results else True
        with _state_lock:
            _state["state"] = "error" if failed else "done"
            _state["finished_at"] = _now_text()
            _state["error"] = error
        try:
            _save_meta(trigger, results, error)
        finally:
            _run_lock.release()
        log.info("Retraining finished (%s)", _state["state"])


def start(trigger="manual"):
    """Start a background run. Returns (started, message)."""
    if database.SessionLocal is None:
        return False, "The database is not configured."
    if not _run_lock.acquire(blocking=False):
        return False, "A retraining run is already in progress."
    with _state_lock:
        _state.update(
            state="running", trigger=trigger, started_at=_now_text(),
            finished_at=None, results=[], error=None,
        )
    try:
        threading.Thread(target=_worker, args=(trigger,), daemon=True, name="retrain").start()
    except Exception:
        _run_lock.release()
        with _state_lock:
            _state["state"] = "error"
        raise
    return True, "Retraining started."


def last_run_info(db):
    """(time, summary) of the last finished run, or (None, None)."""
    at = db.get(AppMeta, "last_retrain_at")
    info = db.get(AppMeta, "last_retrain_info")
    return (at.value if at else None), (info.value if info else None)
