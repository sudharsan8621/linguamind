"""Chat Tutor history: one row per message (from the learner or from the bot)."""
from datetime import datetime
from sqlalchemy import Column, DateTime, Integer, String, Text
from app.database import Base
class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    role = Column(String(8), nullable=False)  # "user" or "bot"
    text = Column(Text, nullable=False)
    link_url = Column(String(200), nullable=False, default="", server_default="")
    link_label = Column(String(80), nullable=False, default="", server_default="")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
