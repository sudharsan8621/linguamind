"""Learning content: lessons, vocabulary words, questions, reading passages and their questions."""
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship
from sqlalchemy.sql import expression

from app.database import Base


class Lesson(Base):
    """A short grammar lesson for one topic (the Mistake Tracker recommends these later)."""

    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True)
    title = Column(String(120), nullable=False)
    title_ta = Column(String(160), nullable=False, default="", server_default="")
    level = Column(String(2), nullable=False, default="A1", server_default="A1", index=True)
    topic = Column(String(40), nullable=False, default="present_simple", index=True)
    summary = Column(String(300), nullable=False, default="", server_default="")
    body = Column(Text, nullable=False, default="")
    examples = Column(Text, nullable=False, default="")  # one example sentence per line
    tamil_tip = Column(Text, nullable=False, default="")
    position = Column(Integer, nullable=False, default=0, server_default="0")
    is_active = Column(Boolean, nullable=False, default=True, server_default=expression.true())
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    @property
    def example_list(self):
        return [line.strip() for line in (self.examples or "").splitlines() if line.strip()]


class Word(Base):
    """A vocabulary word with Tamil meaning, Tamil-letter pronunciation hint and an example."""

    __tablename__ = "words"

    id = Column(Integer, primary_key=True)
    word = Column(String(80), nullable=False, index=True)
    pos = Column(String(20), nullable=False, default="noun", server_default="noun")
    level = Column(String(2), nullable=False, default="A1", server_default="A1", index=True)
    topic = Column(String(40), nullable=False, default="general", server_default="general", index=True)
    tamil = Column(String(200), nullable=False)
    pronunciation_ta = Column(String(200), nullable=False, default="", server_default="")
    example = Column(String(300), nullable=False, default="", server_default="")
    is_active = Column(Boolean, nullable=False, default=True, server_default=expression.true())
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Question(Base):
    """A multiple-choice question: kind is placement, practice or grammar."""

    __tablename__ = "questions"

    id = Column(Integer, primary_key=True)
    kind = Column(String(12), nullable=False, default="practice", server_default="practice", index=True)
    level = Column(String(2), nullable=False, default="A1", server_default="A1", index=True)
    topic = Column(String(40), nullable=False, default="present_simple", index=True)
    prompt = Column(String(500), nullable=False)
    option_a = Column(String(200), nullable=False)
    option_b = Column(String(200), nullable=False)
    option_c = Column(String(200), nullable=False)
    option_d = Column(String(200), nullable=False)
    correct_index = Column(Integer, nullable=False, default=0, server_default="0")  # 0=A ... 3=D
    explanation = Column(String(500), nullable=False, default="", server_default="")
    tamil_hint = Column(String(400), nullable=False, default="", server_default="")
    is_active = Column(Boolean, nullable=False, default=True, server_default=expression.true())
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    @property
    def options(self):
        return [self.option_a, self.option_b, self.option_c, self.option_d]


class Passage(Base):
    """A reading passage. The glossary has one 'word = Tamil meaning' line per word."""

    __tablename__ = "passages"

    id = Column(Integer, primary_key=True)
    title = Column(String(150), nullable=False)
    level = Column(String(2), nullable=False, default="A1", server_default="A1", index=True)
    topic = Column(String(40), nullable=False, default="general", server_default="general", index=True)
    body = Column(Text, nullable=False)
    glossary = Column(Text, nullable=False, default="")
    word_count = Column(Integer, nullable=False, default=0, server_default="0")
    is_active = Column(Boolean, nullable=False, default=True, server_default=expression.true())
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    questions = relationship(
        "PassageQuestion",
        back_populates="passage",
        cascade="all, delete-orphan",
        order_by="PassageQuestion.position",
    )

    @property
    def glossary_items(self):
        items = []
        for line in (self.glossary or "").splitlines():
            english, sep, tamil = line.partition("=")
            if sep and english.strip() and tamil.strip():
                items.append((english.strip(), tamil.strip()))
        return items

    @property
    def paragraphs(self):
        return [part.strip() for part in (self.body or "").split("\n\n") if part.strip()]


class PassageQuestion(Base):
    """A comprehension question that belongs to one passage."""

    __tablename__ = "passage_questions"

    id = Column(Integer, primary_key=True)
    passage_id = Column(Integer, ForeignKey("passages.id", ondelete="CASCADE"), nullable=False, index=True)
    prompt = Column(String(500), nullable=False)
    option_a = Column(String(200), nullable=False)
    option_b = Column(String(200), nullable=False)
    option_c = Column(String(200), nullable=False)
    option_d = Column(String(200), nullable=False)
    correct_index = Column(Integer, nullable=False, default=0, server_default="0")
    explanation = Column(String(500), nullable=False, default="", server_default="")
    position = Column(Integer, nullable=False, default=0, server_default="0")

    passage = relationship("Passage", back_populates="questions")

    @property
    def options(self):
        return [self.option_a, self.option_b, self.option_c, self.option_d]
