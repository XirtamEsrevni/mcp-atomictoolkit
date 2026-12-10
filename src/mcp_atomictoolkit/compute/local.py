"""Local in-process backend wrapping the existing JobStore."""

from __future__ import annotations

from typing import Any, Dict, Optional

from mcp_atomictoolkit.jobs import STORE


class LocalBackend:
    name = "local"

    def submit(self, kind: str, params: Dict[str, Any], job_id: str) -> Dict[str, Any]:
        # The actual runner is supplied by the caller (job_workflows) and executed
        # inside STORE.submit. This method is a thin marker; real submission
        # still happens in the workflow layer for local mode.
        return {
            "backend": self.name,
            "external_id": None,
            "status": "queued",
            "message": "Using local JobStore (process-local).",
        }

    def status(self, job_id: str, external_id: Optional[str] = None) -> Dict[str, Any]:
        try:
            return STORE.get(job_id)
        except KeyError:
            return {"status": "error", "error": {"type": "KeyError", "message": f"Unknown job {job_id}"}}

    def cancel(self, job_id: str, external_id: Optional[str] = None) -> Dict[str, Any]:
        try:
            return STORE.request_cancel(job_id)
        except KeyError:
            return {"status": "error", "error": {"type": "KeyError", "message": f"Unknown job {job_id}"}}
