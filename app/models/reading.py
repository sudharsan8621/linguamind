"""Reading Practice attempts: one row each time a learner finishes a passage quiz.

These rows also help training: when learners of a level answer a passage well,
the reading difficulty classifier treats that passage's level label as confirmed.
"""
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, Integer, String, Text

from app.database import Base


class ReadingAttempt(Base):
    __tablename__ = "reading_attempts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    passage_id = Column(Integer, nullable=False, index=True)
    level = Column(String(2))  # level of the passage
    user_level = Column(String(2))  # learner level at that time
    correct_count = Column(Integer, nullable=False, default=0)
    total = Column(Integer, nullable=False, default=0)
    answers = Column(Text)  # JSON with the chosen letters and correct flags
    time_taken = Column(Float)  # seconds from opening the passage to submitting
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
