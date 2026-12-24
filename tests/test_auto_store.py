"""Auto-offload attaches storage_key when enabled."""
import os
import tempfile
from pathlib import Path

from mcp_atomictoolkit.artifact_store import with_downloadable_artifacts


def test_auto_store_attaches_key(monkeypatch, tmp_path):
    monkeypatch.setenv("ATOMIC_ALWAYS_OFFLOAD", "1")
    monkeypatch.setenv("ATOMIC_OBJECT_STORE_DIR", str(tmp_path / "store"))
    f = tmp_path / "struct.extxyz"
    f.write_text("1\nCu\nCu 0 0 0\n")
    result = with_downloadable_artifacts({"status": "ok", "output_filepath": str(f)})
    arts = result.get("artifacts") or []
    assert arts, "expected artifacts"
    assert arts[0].get("storage_key")
    assert arts[0].get("sha256")
    assert arts[0].get("durable") is True
