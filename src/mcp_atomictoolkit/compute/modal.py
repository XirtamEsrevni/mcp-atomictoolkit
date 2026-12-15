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


def _upload_inputs(params: Dict[str, Any], job_id: str) -> Dict[str, Any]:
    """Upload any local input files referenced in params to the Modal volume.

    Recognizes:
    - input_filepath (MD, phonons)
    - initial_filepath / final_filepath (NEB)
    """
    vol = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    remote_paths = {}
    keys = ["input_filepath", "initial_filepath", "final_filepath"]
    with vol.batch_upload() as batch:
        for key in keys:
            local = params.get(key)
            if not local or not Path(local).exists():
                continue
            suffix = Path(local).suffix or ".extxyz"
            remote = f"/{job_id}/{key}{suffix}"
            batch.put_file(local, remote)
            remote_paths[f"remote_{key}"] = f"/artifacts{remote}"
    return {**params, **remote_paths}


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
        """Spawn the job on Modal and return the FunctionCall object_id."""
        try:
            fn = self._get_function()
            params = _upload_inputs(params, job_id)
            call = fn.spawn(kind=kind, params=params, job_id=job_id)
            return {
                "backend": self.name,
                "external_id": call.object_id,
                "status": "queued",
                "message": f"Spawned on Modal app '{APP_NAME}'.",
                "modal_app": APP_NAME,
                "modal_function": FUNCTION_NAME,
                "remote_paths": {k: v for k, v in params.items() if k.startswith("remote_")},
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
