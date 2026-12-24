"""Basic provenance helpers for long-running jobs.

Records job parameters, input hashes, and timestamps for reconnect and inspection.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


def compute_file_sha256(filepath: str) -> Optional[str]:
    path = Path(filepath)
    if not path.exists():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_job_provenance(
    job_kind: str,
    input_filepath: str,
    parameters: Dict[str, Any],
    backend: str = "local",
    notes: str = "",
) -> Dict[str, Any]:
    """Build a provenance dict for a submitted job."""
    return {
        "job_kind": job_kind,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "backend": backend,
        "input_file": str(Path(input_filepath).absolute()),
        "input_sha256": compute_file_sha256(input_filepath),
        "parameters": parameters,
        "notes": notes,
    }


def save_job_provenance(provenance: Dict[str, Any], output_filepath: str) -> str:
    """Write provenance JSON next to job outputs."""
    out = Path(output_filepath)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(provenance, indent=2))
    return str(out.absolute())
