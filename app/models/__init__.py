"""Import every model here so Base.metadata.create_all() knows about all tables."""
from app.models.app_meta import AppMeta  # noqa: F401
from app.models.chat import ChatMessage  # noqa: F401
from app.models.content import Lesson, Passage, PassageQuestion, Question, Word  # noqa: F401
from app.models.learning import Interaction, PlacementSession  # noqa: F401
from app.models.login_attempt import LoginAttempt  # noqa: F401
from app.models.ml_model import ModelVersion  # noqa: F401
from app.models.reading import ReadingAttempt  # noqa: F401
from app.models.user import User  # noqa: F401
from app.models.vocab import WordProgress  # noqa: F401
from app.models.writing import TextSubmission  # noqa: F401
__all__ = [
    "AppMeta",
    "ChatMessage",
    "Interaction",
    "Lesson",
    "LoginAttempt",
    "ModelVersion",
    "Passage",
    "PassageQuestion",
    "PlacementSession",
    "Question",
    "ReadingAttempt",
    "TextSubmission",
    "User",
    "Word",
    "WordProgress",
]
