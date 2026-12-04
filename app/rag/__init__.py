"""Offline guidance corpus: retrieve after the classifier, then check citations.

Import explain from app.rag.explain. Keeping that name off this package avoids hiding
the explain submodule.
"""

from app.rag.after_classifier import guidance_needed, run_after_classifier
from app.rag.retrieve import get_index, load_index, retrieve

__all__ = [
    "get_index",
    "guidance_needed",
    "load_index",
    "retrieve",
    "run_after_classifier",
]
