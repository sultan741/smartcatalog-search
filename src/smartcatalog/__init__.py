"""Local, rule-based catalog search. No embeddings or external services."""
from .engine import SearchEngine
from .catalog import load_catalog

__all__ = ["SearchEngine", "load_catalog"]
