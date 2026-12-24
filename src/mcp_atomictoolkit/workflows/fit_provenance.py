"""Basic provenance helpers for analytical potential fits.

Records input file hash, method, timestamp, and parameters for later inspection.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


def compute_file_sha256(filepath: str) -> str:
    """Return hex SHA-256 of a file."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_fit_provenance(
    method: str,
    input_filepath: str,
    parameters: Dict[str, Any],
    notes: str = "",
) -> Dict[str, Any]:
    """Build a provenance dict for a fit."""
    path = Path(input_filepath)
    return {
        "method": method,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "input_file": str(path.absolute()),
        "input_sha256": compute_file_sha256(str(path)) if path.exists() else None,
        "parameters": parameters,
        "notes": notes,
    }


def save_fit_with_provenance(
    parameters: Dict[str, Any],
    provenance: Dict[str, Any],
    output_filepath: str,
) -> str:
    """Write parameters + provenance to JSON."""
    payload = {"parameters": parameters, "provenance": provenance}
    out = Path(output_filepath)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2))
    return str(out.absolute())
