"""Spaced repetition progress: one row per learner and word."""
from datetime import datetime

from sqlalchemy import Column, Date, DateTime, Float, Integer, UniqueConstraint

from app.database import Base


class WordProgress(Base):
    __tablename__ = "word_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "word_id", name="uq_word_progress_user_word"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    word_id = Column(Integer, nullable=False, index=True)
    # SM-2 state
    ease = Column(Float, nullable=False, default=2.5)  # "ease factor", never below 1.3
    interval_days = Column(Integer, nullable=False, default=0)
    repetitions = Column(Integer, nullable=False, default=0)  # successful reviews in a row
    lapses = Column(Integer, nullable=False, default=0)  # how many times the learner forgot it
    review_count = Column(Integer, nullable=False, default=0)  # all reviews, also used as a double-click token
    introduced_on = Column(Date, nullable=False)
    due_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    last_reviewed_at = Column(DateTime)
    shown_at = Column(DateTime)  # when the card front was shown (to measure time taken)
