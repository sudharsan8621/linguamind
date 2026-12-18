"""Small key/value table used for startup bookkeeping (boot counter etc.)."""
from sqlalchemy import Column, DateTime, String, func

from app.database import Base


class AppMeta(Base):
    __tablename__ = "app_meta"

    key = Column(String(100), primary_key=True)
    value = Column(String(500), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
