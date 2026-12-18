"""Runs at startup: make sure synthetic data and an active level model exist."""
from app import database
from app.ml import level_model, log, registry, synthetic


def ensure_models():
    """Create synthetic training data and train the first model when the DB has none.

    Any failure is logged and swallowed: the app still starts and placement falls back
    to the rule-based level until a model exists.
    """
    if database.SessionLocal is None:
        log("DATABASE_URL is missing - model bootstrap skipped")
        return
    db = database.SessionLocal()
    try:
        synthetic.ensure_synthetic(db)
        version, bundle = registry.get_bundle(db, level_model.MODEL_NAME)
        if bundle is None:
            log("No usable level model in the database - training the first one")
            level_model.run_level_training(db, reason="startup", force_accept=True)
        else:
            log(f"Level model v{version} loaded from the database")
    except Exception as exc:
        db.rollback()
        log(f"Model bootstrap failed (app keeps running): {exc!r}")
    finally:
        db.close()
