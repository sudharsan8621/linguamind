"""Learner activity tables: placement sessions and the interaction log used as training data."""
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from app.database import Base


class PlacementSession(Base):
    __tablename__ = "placement_sessions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    status = Column(String(12), nullable=False, default="active", index=True)  # active / finished
    started_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    finished_at = Column(DateTime)
    # comma separated ids of questions already asked in this session
    asked_ids = Column(Text, nullable=False, default="")
    current_question_id = Column(Integer)
    question_started_at = Column(DateTime)
    question_count = Column(Integer, nullable=False, default=0)
    correct_count = Column(Integer, nullable=False, default=0)
    # result
    final_level = Column(String(2))
    rule_level = Column(String(2))
    ml_level = Column(String(2))
    confidence = Column(Float)
    theta = Column(Float)
    model_version = Column(Integer)
    probabilities = Column(Text)  # JSON: {"A1": 0.02, ...}


class Interaction(Base):
    """One answered question. Real and synthetic rows live together; is_synthetic tells them apart."""

    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, index=True)
    # groups the answers of one placement session: "ps-<id>" (real) or "syn-00001" (synthetic)
    session_ref = Column(String(40), index=True)
    kind = Column(String(20), nullable=False, index=True)  # placement, practice, grammar ...
    question_id = Column(Integer)
    level = Column(String(2))  # level of the question
    topic = Column(String(40), index=True)
    chosen = Column(String(1))
    correct = Column(Boolean, nullable=False, default=False)
    time_taken = Column(Float)  # seconds
    user_level = Column(String(2))  # true level (synthetic) or learner level at that time
    is_synthetic = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
