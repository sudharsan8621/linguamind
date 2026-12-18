"""Import every model here so Base.metadata.create_all() knows about all tables."""
from app.models.app_meta import AppMeta  # noqa: F401
from app.models.content import Lesson, Passage, PassageQuestion, Question, Word  # noqa: F401
from app.models.login_attempt import LoginAttempt  # noqa: F401
from app.models.user import User  # noqa: F401

__all__ = [
    "AppMeta",
    "Lesson",
    "LoginAttempt",
    "Passage",
    "PassageQuestion",
    "Question",
    "User",
    "Word",
]
