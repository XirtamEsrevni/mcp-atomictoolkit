"""Lightweight object-storage stub for large artifacts.

Currently local filesystem; can be extended to S3/Modal volumes later.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional


def local_artifact_uri(filepath: str, base_url: str = "file://") -> str:
    """Return a local file URI for an artifact."""
    p = Path(filepath).absolute()
    return f"{base_url}{p}"


def note_object_storage(path: str, note: str = "local") -> dict:
    """Return a small dict describing storage location."""
    return {
        "path": str(Path(path).absolute()),
        "uri": local_artifact_uri(path),
        "backend": note,
        "durable": note != "local",
    }
