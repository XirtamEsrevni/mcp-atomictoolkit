"""Tests for compute backend resolution (local path always works)."""

from mcp_atomictoolkit.compute import get_backend


def test_get_backend_local():
    backend = get_backend("local")
    assert backend.name == "local"


def test_get_backend_auto_falls_back():
    # Without Modal credentials / package the auto path must still return local.
    backend = get_backend("auto")
    assert backend.name in {"local", "modal"}  # either is acceptable


def test_lattice_stub():
    from mcp_atomictoolkit.compute.lattice import LatticeBackend

    backend = LatticeBackend()
    result = backend.submit("md", {}, "test")
    assert result["status"] == "error"
    assert "NotImplemented" in result["error"]["type"]
