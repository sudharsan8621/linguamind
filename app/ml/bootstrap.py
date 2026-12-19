"""Train the first models at startup if the database has none. Never raises."""
from sqlalchemy import func, select

from app import database
from app.ml import grammar_model, level_model, log, reading_model, registry, synthetic, writing_model
from app.models.content import Passage


def _ensure_one(db, name: str, trainer, label: str) -> None:
    """Load the active model from the DB, or train a first one. One failure must not block the others."""
    try:
        version, bundle = registry.get_bundle(db, name)
        if bundle is None:
            trainer(db, reason="startup", force_accept=True)
        else:
            log(f"{label} model v{version} loaded from the database")
    except Exception as exc:
        db.rollback()
        log(f"{label} model startup check failed: {exc}")


def _top_up_passages(db) -> None:
    """A1/A2 passages were added after the first seed. If the database has none, add the missing ones."""
    try:
        easy = db.scalar(select(func.count(Passage.id)).where(Passage.level.in_(("A1", "A2")))) or 0
        if easy == 0:
            from app.seed import loader
            added = loader.sync_passages(db)
            db.commit()
            log(f"Reading passages top-up: added {added} passages")
    except Exception as exc:
        db.rollback()
        log(f"Reading passages top-up failed: {exc}")


def ensure_models() -> None:
    if database.SessionLocal is None:
        return
    db = None
    try:
        db = database.SessionLocal()
        try:
            synthetic.ensure_synthetic(db)
        except Exception as exc:
            db.rollback()
            log(f"Synthetic data step failed: {exc}")
        _top_up_passages(db)   # must run before the reading model trains on passages
        _ensure_one(db, level_model.MODEL_NAME, level_model.run_level_training, "Level")
        _ensure_one(db, grammar_model.MODEL_NAME, grammar_model.run_grammar_training, "Grammar")
        _ensure_one(db, writing_model.MODEL_NAME, writing_model.run_writing_training, "Writing")
        _ensure_one(db, reading_model.MODEL_NAME, reading_model.run_reading_training, "Reading")
    except Exception as exc:
        log(f"Model bootstrap failed: {exc}")
        try:
            if db is not None:
                db.rollback()
        except Exception:
            pass
    finally:
        if db is not None:
            db.close()
