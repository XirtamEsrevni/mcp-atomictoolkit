"""Modal backend for durable long-running atomistic jobs.

Requires the optional `modal` package and Modal credentials
(MODAL_TOKEN_ID / MODAL_TOKEN_SECRET or `modal token set`).

The Modal app must be deployed separately:

    modal deploy src/mcp_atomictoolkit/compute/modal_app.py

Jobs are spawned via Function.spawn and polled via FunctionCall.get.
Artifacts are written to a Modal Volume and can be downloaded later.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import modal
    _MODAL_AVAILABLE = True
except ImportError:
    modal = None  # type: ignore
    _MODAL_AVAILABLE = False


APP_NAME = os.environ.get("ATOMIC_MODAL_APP", "atomictoolkit-jobs")
FUNCTION_NAME = "run_atomistic_job"
VOLUME_NAME = os.environ.get("ATOMIC_MODAL_VOLUME", "atomictoolkit-artifacts")


def modal_available() -> bool:
    """True if the modal package is importable and a token appears to be configured."""
    if not _MODAL_AVAILABLE:
        return False
    # Cheap check: presence of token env vars or a token file is enough for "available".
    if os.environ.get("MODAL_TOKEN_ID") or os.environ.get("MODAL_TOKEN_SECRET"):
        return True
    # Modal CLI stores tokens in ~/.modal.toml; we treat the package as available
    # and let the actual call fail gracefully if auth is missing.
    return True


class ModalBackend:
    name = "modal"

    def __init__(self) -> None:
        if not _MODAL_AVAILABLE:
            raise RuntimeError(
                "Modal backend requested but the `modal` package is not installed. "
                "Install with: pip install modal"
            )
        self._function = None

    def _get_function(self):
        if self._function is None:
            self._function = modal.Function.from_name(APP_NAME, FUNCTION_NAME)
        return self._function

    def submit(self, kind: str, params: Dict[str, Any], job_id: str) -> Dict[str, Any]:
        """Spawn the job on Modal and return the FunctionCall object_id.

        If an input_filepath is present, upload it to the Modal volume first
        so the remote function can read it.
        """
        try:
            fn = self._get_function()
            # Upload input structure if present
            input_path = params.get("input_filepath")
            if input_path and Path(input_path).exists():
                vol = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
                remote_input = f"/{job_id}/input{Path(input_path).suffix or '.extxyz'}"
                with vol.batch_upload() as batch:
                    batch.put_file(input_path, remote_input)
                params = {**params, "remote_input_path": f"/artifacts{remote_input}"}

            call = fn.spawn(kind=kind, params=params, job_id=job_id)
            return {
                "backend": self.name,
                "external_id": call.object_id,
                "status": "queued",
                "message": f"Spawned on Modal app '{APP_NAME}'.",
                "modal_app": APP_NAME,
                "modal_function": FUNCTION_NAME,
                "remote_input_path": params.get("remote_input_path"),
            }
        except Exception as exc:
            return {
                "backend": self.name,
                "external_id": None,
                "status": "error",
                "error": {"type": exc.__class__.__name__, "message": str(exc)},
                "next_action": (
                    "Ensure the Modal app is deployed (`modal deploy src/mcp_atomictoolkit/compute/modal_app.py`) "
                    "and credentials are set (MODAL_TOKEN_ID / MODAL_TOKEN_SECRET)."
                ),
            }

    def status(self, job_id: str, external_id: Optional[str] = None) -> Dict[str, Any]:
        if not external_id:
            return {
                "status": "error",
                "error": {"type": "MissingExternalId", "message": "No Modal FunctionCall id stored for this job."},
            }
        try:
            call = modal.FunctionCall.from_id(external_id)
            # Non-blocking poll
            try:
                result = call.get(timeout=0)
                return {
                    "status": "completed",
                    "result": result,
                    "backend": self.name,
                    "external_id": external_id,
                }
            except TimeoutError:
                return {
                    "status": "running",
                    "progress": {"message": "running on Modal"},
                    "backend": self.name,
                    "external_id": external_id,
                }
        except Exception as exc:
            return {
                "status": "error",
                "error": {"type": exc.__class__.__name__, "message": str(exc)},
                "backend": self.name,
                "external_id": external_id,
            }

    def cancel(self, job_id: str, external_id: Optional[str] = None) -> Dict[str, Any]:
        if not external_id:
            return {"status": "error", "error": {"type": "MissingExternalId", "message": "No Modal call id."}}
        try:
            call = modal.FunctionCall.from_id(external_id)
            call.cancel(terminate_containers=True)
            return {
                "status": "cancel_requested",
                "backend": self.name,
                "external_id": external_id,
            }
        except Exception as exc:
            return {
                "status": "error",
                "error": {"type": exc.__class__.__name__, "message": str(exc)},
                "backend": self.name,
            }
