"""Tests for durable local object storage."""
import tempfile
from pathlib import Path

from mcp_atomictoolkit.storage import LocalObjectStore


def test_put_get_roundtrip_and_restart():
    with tempfile.TemporaryDirectory() as tmp:
        store = LocalObjectStore(root=tmp)
        src = Path(tmp) / "hello.txt"
        src.write_text("copper")
        meta = store.put(str(src))
        assert meta["sha256"]
        assert store.exists(meta["key"])

        # Simulate restart by constructing a new store on the same root
        store2 = LocalObjectStore(root=tmp)
        got = store2.get(meta["key"])
        assert Path(got["local_path"]).read_text() == "copper"
        assert store2.list()[0]["key"] == meta["key"]
