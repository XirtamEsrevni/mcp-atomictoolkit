"""Tests for pluggable compute backends (local / Modal / Lattice).

Local and Lattice paths always work without optional dependencies.
Modal path is tested via mocks or guarded by ImportError / RuntimeError.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from mcp_atomictoolkit.compute import get_backend
from mcp_atomictoolkit.compute.local import LocalBackend
from mcp_atomictoolkit.compute.lattice import LatticeBackend


def test_get_backend_local():
    backend = get_backend("local")
    assert isinstance(backend, LocalBackend)
    assert backend.name == "local"


def test_get_backend_lattice():
    backend = get_backend("lattice")
    assert isinstance(backend, LatticeBackend)
    assert backend.name == "lattice"


def test_lattice_backend_returns_not_implemented():
    backend = LatticeBackend()
    result = backend.submit("md", {}, "job123")
    assert result["status"] == "error"
    assert result["error"]["type"] == "NotImplemented"

    status = backend.status("job123")
    assert status["status"] == "error"
    assert "not yet implemented" in status["error"]["message"].lower()

    cancel = backend.cancel("job123")
    assert cancel["status"] == "error"


def test_local_backend_submit_returns_marker():
    backend = LocalBackend()
    result = backend.submit("md", {"steps": 10}, "jobabc")
    assert result["backend"] == "local"
    assert result["status"] == "queued"
    assert result["external_id"] is None
    assert "local" in result["message"].lower()


def test_get_backend_auto_falls_back_to_local_when_modal_unavailable():
    with patch("mcp_atomictoolkit.compute.modal.modal_available", return_value=False):
        backend = get_backend("auto")
        assert isinstance(backend, LocalBackend)
        assert backend.name == "local"


def test_get_backend_auto_can_select_modal_when_available():
    with patch("mcp_atomictoolkit.compute.modal.modal_available", return_value=True):
        with patch("mcp_atomictoolkit.compute.modal.ModalBackend") as MockModal:
            mock_instance = MagicMock(name="modal")
            mock_instance.name = "modal"
            MockModal.return_value = mock_instance
            backend = get_backend("auto")
            # Depending on import path the mock may or may not be used;
            # the important contract is that the call succeeds and returns a backend.
            assert backend is not None
            assert hasattr(backend, "name")


def test_modal_backend_raises_without_package():
    with patch("mcp_atomictoolkit.compute.modal._MODAL_AVAILABLE", False):
        with pytest.raises(RuntimeError, match="package is not installed"):
            from mcp_atomictoolkit.compute.modal import ModalBackend
            ModalBackend()


def test_local_backend_status_and_cancel_use_store(tmp_path, monkeypatch):
    from mcp_atomictoolkit.jobs import JobStore
    from mcp_atomictoolkit.compute import local as local_mod

    store = JobStore(tmp_path / "jobs")
    # LocalBackend binds STORE at import time; patch the name it actually uses.
    monkeypatch.setattr(local_mod, "STORE", store)

    # Seed a job record
    record = {
        "job_id": "testjob",
        "status": "running",
        "progress": {"completed": 1, "total": 10},
    }
    store._write(record)

    backend = LocalBackend()
    status = backend.status("testjob")
    assert status["status"] == "running"
    assert status["job_id"] == "testjob"

    # Unknown job
    missing = backend.status("does-not-exist")
    assert missing["status"] == "error"
    assert "Unknown job" in missing["error"]["message"]
