"""Basic provenance helpers for dataset generation and curation.

Records source structures, calculator used, generation parameters, and SHA-256 hashes.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def compute_file_sha256(filepath: str) -> Optional[str]:
    """Return hex SHA-256 of a file, or None if missing."""
    path = Path(filepath)
    if not path.exists():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_dataset_provenance(
    name: str,
    source_files: List[str],
    calculator_name: str,
    generation_params: Dict[str, Any],
    notes: str = "",
) -> Dict[str, Any]:
    """Build a provenance dict for a generated dataset."""
    sources = []
    for fp in source_files:
        sources.append({
            "path": str(Path(fp).absolute()),
            "sha256": compute_file_sha256(fp),
        })
    return {
        "name": name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "calculator": calculator_name,
        "sources": sources,
        "generation_params": generation_params,
        "notes": notes,
    }


def save_dataset_manifest(
    structures: List[Dict[str, Any]],
    provenance: Dict[str, Any],
    output_filepath: str,
) -> str:
    """Write a simple JSON manifest with structures list + provenance."""
    payload = {
        "structures": structures,
        "provenance": provenance,
        "count": len(structures),
    }
    out = Path(output_filepath)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2))
    return str(out.absolute())
