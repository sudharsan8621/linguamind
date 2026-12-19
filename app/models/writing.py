"""Text submitted by learners (Grammar Checker and Writing Practice).
These rows are also training data: the grammar classifier and the writing score model
read them when they retrain. Synthetic rows are flagged with is_synthetic=True.
"""
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from app.database import Base


class TextSubmission(Base):
    __tablename__ = "text_submissions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, index=True)
    kind = Column(String(12), nullable=False, index=True)  # grammar / writing
    text = Column(Text, nullable=False)
    # grammar: main error category (tense, article, ...) or "ok"
    label = Column(String(20))
    # writing: total score 0-100
    score = Column(Float)
    # JSON with the full result shown to the learner
    result = Column(Text)
    model_version = Column(Integer)
    is_synthetic = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
