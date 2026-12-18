"""Import every model here so Base.metadata.create_all() knows about all tables."""
from app.models.app_meta import AppMeta  # noqa: F401

__all__ = ["AppMeta"]
