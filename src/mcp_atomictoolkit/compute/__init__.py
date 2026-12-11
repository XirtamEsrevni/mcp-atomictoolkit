"""Compute backends for long-running atomistic jobs.

Local backend uses the in-process JobStore (survives only while the process lives).
Modal backend offloads to Modal serverless functions for durable, scalable compute.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Protocol


class ComputeBackend(Protocol):
    """Protocol for pluggable compute backends."""

    name: str

    def submit(
        self,
        kind: str,
        params: Dict[str, Any],
        job_id: str,
    ) -> Dict[str, Any]:
        """Submit a job. Returns a record fragment with external_id / status."""
        ...

    def status(self, job_id: str, external_id: Optional[str] = None) -> Dict[str, Any]:
        """Return current status / progress / result for the job."""
        ...

    def cancel(self, job_id: str, external_id: Optional[str] = None) -> Dict[str, Any]:
        """Request cancellation."""
        ...


def get_backend(name: str = "auto") -> ComputeBackend:
    """Resolve a backend by name. 'auto' prefers Modal when configured, else local."""
    from mcp_atomictoolkit.compute.local import LocalBackend
    from mcp_atomictoolkit.compute.modal import ModalBackend, modal_available
    from mcp_atomictoolkit.compute.lattice import LatticeBackend

    name = (name or "auto").lower()
    if name == "local":
        return LocalBackend()
    if name == "modal":
        return ModalBackend()
    if name == "lattice":
        return LatticeBackend()
    # auto
    if modal_available():
        return ModalBackend()
    return LocalBackend()
