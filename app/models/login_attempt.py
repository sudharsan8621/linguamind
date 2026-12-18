"""Login / register / password-change attempts, used for rate limiting."""
from sqlalchemy import Boolean, Column, DateTime, Integer, String, func

from app.database import Base


class LoginAttempt(Base):
    __tablename__ = "login_attempts"

    id = Column(Integer, primary_key=True)
    kind = Column(String(20), nullable=False, index=True)  # login | register | password
    ip = Column(String(64), nullable=False, default="", index=True)
    key = Column(String(255), nullable=False, default="", index=True)  # email or user id
    success = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
