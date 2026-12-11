"""Lattice / other GPU-cloud backend stub.

Lattice (https://lattice-preview.vercel.app/) offers pods + serverless GPU
compute. This class is a placeholder that implements the ComputeBackend
protocol so the rest of the system can route to it once the API is wired.

Until the real client is added, submit/status/cancel raise a clear error.
"""

from __future__ import annotations

from typing import Any, Dict, Optional


class LatticeBackend:
    name = "lattice"

    def submit(self, kind: str, params: Dict[str, Any], job_id: str) -> Dict[str, Any]:
        return {
            "backend": self.name,
            "external_id": None,
            "status": "error",
            "error": {
                "type": "NotImplemented",
                "message": (
                    "Lattice backend is stubbed. Implement the gpuctl / API client "
                    "and volume/pod lifecycle, then remove this error."
                ),
            },
        }

    def status(self, job_id: str, external_id: Optional[str] = None) -> Dict[str, Any]:
        return {
            "status": "error",
            "error": {"type": "NotImplemented", "message": "Lattice backend not yet implemented."},
        }

    def cancel(self, job_id: str, external_id: Optional[str] = None) -> Dict[str, Any]:
        return {
            "status": "error",
            "error": {"type": "NotImplemented", "message": "Lattice backend not yet implemented."},
        }
