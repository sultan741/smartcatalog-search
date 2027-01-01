"""Local, rule-based catalog search. No embeddings or external services."""
from .engine import SearchEngine
from .catalog import load_catalog

from .config import SearchConfig
from .query import UnsupportedQuery

__all__ = ["SearchEngine", "load_catalog", "SearchConfig", "UnsupportedQuery"]
