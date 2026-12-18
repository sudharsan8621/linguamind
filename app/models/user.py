"""Learner and admin accounts. Progress fields (xp, streak, level) are used from later phases."""
from sqlalchemy import Boolean, Column, Date, DateTime, Integer, String, func
from sqlalchemy.sql import expression

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(254), unique=True, nullable=False, index=True)
    full_name = Column(String(80), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="learner", server_default="learner")
    is_active = Column(Boolean, nullable=False, default=True, server_default=expression.true())

    # Learning state (filled by the placement test, XP and streak logic in later phases)
    level = Column(String(2), nullable=False, default="A1", server_default="A1")
    placement_done = Column(Boolean, nullable=False, default=False, server_default=expression.false())
    xp = Column(Integer, nullable=False, default=0, server_default="0")
    streak_days = Column(Integer, nullable=False, default=0, server_default="0")
    best_streak = Column(Integer, nullable=False, default=0, server_default="0")
    last_active_on = Column(Date, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def first_name(self) -> str:
        return (self.full_name or "").split(" ")[0]
