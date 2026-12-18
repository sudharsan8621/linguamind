"""Versioned ML models. Render's disk is ephemeral, so the trained model lives in this table."""
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)

from app.database import Base


class ModelVersion(Base):
    __tablename__ = "model_versions"
    __table_args__ = (
        UniqueConstraint("model_name", "version", name="uq_model_versions_name_version"),
    )

    id = Column(Integer, primary_key=True)
    model_name = Column(String(60), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    is_active = Column(Boolean, nullable=False, default=False, index=True)
    # accepted = became (or stayed) the active model, rejected = candidate was not better
    status = Column(String(20), nullable=False, default="accepted")
    accuracy = Column(Float)
    f1 = Column(Float)
    mae = Column(Float)
    train_rows = Column(Integer, default=0)
    test_rows = Column(Integer, default=0)
    real_rows = Column(Integer, default=0)
    notes = Column(Text)
    # joblib bytes. Rejected and old versions keep no blob, to save database space.
    blob = Column(LargeBinary)
