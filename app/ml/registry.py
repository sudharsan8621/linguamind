"""Versioned model storage in the database.

Models are only ever loaded from our own model_versions table, never from a file path
or any user input.
"""
import io

import joblib
from sqlalchemy import func, select, update

from app.ml import log
from app.models.ml_model import ModelVersion

# name -> (version, bundle). Avoids un-pickling the model on every request.
_CACHE = {}


def dump_bundle(bundle):
    buf = io.BytesIO()
    joblib.dump(bundle, buf, compress=3)
    return buf.getvalue()


def load_bundle(blob):
    return joblib.load(io.BytesIO(blob))


def get_bundle(db, name):
    """Return (version, bundle) of the active model. bundle is None if missing or unreadable."""
    row = db.execute(
        select(ModelVersion.version)
        .where(ModelVersion.model_name == name)
        .where(ModelVersion.is_active.is_(True))
        .order_by(ModelVersion.version.desc())
        .limit(1)
    ).first()
    if row is None:
        return None, None
    version = row[0]
    cached = _CACHE.get(name)
    if cached and cached[0] == version:
        return version, cached[1]
    blob = db.execute(
        select(ModelVersion.blob)
        .where(ModelVersion.model_name == name)
        .where(ModelVersion.version == version)
    ).scalar()
    if not blob:
        return version, None
    try:
        bundle = load_bundle(bytes(blob))
    except Exception as exc:  # for example a scikit-learn upgrade changed the pickle format
        log(f"Could not load model '{name}' v{version}: {exc!r}")
        return version, None
    _CACHE[name] = (version, bundle)
    return version, bundle


def next_version(db, name):
    current = db.execute(
        select(func.max(ModelVersion.version)).where(ModelVersion.model_name == name)
    ).scalar()
    return (current or 0) + 1


def save_version(
    db,
    name,
    *,
    blob,
    status,
    accuracy,
    f1,
    mae,
    train_rows,
    test_rows,
    real_rows,
    notes,
    activate,
):
    """Insert a new version row. If activate is True it becomes the only active version."""
    version = next_version(db, name)
    if activate:
        db.execute(
            update(ModelVersion)
            .where(ModelVersion.model_name == name)
            .where(ModelVersion.is_active.is_(True))
            .values(is_active=False)
        )
    row = ModelVersion(
        model_name=name,
        version=version,
        is_active=bool(activate),
        status=status,
        accuracy=accuracy,
        f1=f1,
        mae=mae,
        train_rows=train_rows,
        test_rows=test_rows,
        real_rows=real_rows,
        notes=notes,
        blob=blob,
    )
    db.add(row)
    db.commit()
    _CACHE.pop(name, None)
    prune_blobs(db, name)
    return row


def prune_blobs(db, name, keep=3):
    """Keep the model files of the newest `keep` versions only (the active one is always kept)."""
    rows = db.execute(
        select(ModelVersion.id, ModelVersion.is_active)
        .where(ModelVersion.model_name == name)
        .where(ModelVersion.blob.is_not(None))
        .order_by(ModelVersion.version.desc())
    ).all()
    for row_id, is_active in rows[keep:]:
        if not is_active:
            db.execute(update(ModelVersion).where(ModelVersion.id == row_id).values(blob=None))
    db.commit()
