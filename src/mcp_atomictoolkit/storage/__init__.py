"""Durable object storage for artifacts that must survive process restarts.

Local backend is always available (filesystem + JSON index).
Optional S3-compatible backend is used when ATOMIC_S3_BUCKET and boto3 are present.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


class ObjectStore(ABC):
    name: str

    @abstractmethod
    def put(self, local_path: str, key: Optional[str] = None) -> Dict[str, Any]:
        """Store a file. Returns metadata including key, sha256, size, uri."""

    @abstractmethod
    def get(self, key: str, dest_path: Optional[str] = None) -> Dict[str, Any]:
        """Retrieve a stored object to dest_path (or a default location)."""

    @abstractmethod
    def list(self, prefix: str = "") -> List[Dict[str, Any]]:
        """List stored objects."""

    @abstractmethod
    def exists(self, key: str) -> bool:
        ...


class LocalObjectStore(ObjectStore):
    """Filesystem store with a JSON index. Survives process restarts."""

    name = "local"

    def __init__(self, root: Optional[str] = None) -> None:
        self.root = Path(root or os.environ.get("ATOMIC_OBJECT_STORE_DIR", "object_store")).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.index_path = self.root / "index.json"
        self._index: Dict[str, Dict[str, Any]] = {}
        if self.index_path.exists():
            try:
                self._index = json.loads(self.index_path.read_text())
            except Exception:
                self._index = {}

    def _save_index(self) -> None:
        self.index_path.write_text(json.dumps(self._index, indent=2))

    def put(self, local_path: str, key: Optional[str] = None) -> Dict[str, Any]:
        src = Path(local_path).expanduser().resolve()
        if not src.exists() or not src.is_file():
            raise FileNotFoundError(f"Cannot store missing file: {local_path}")
        digest = _sha256_file(src)
        key = key or f"{digest[:2]}/{digest}{src.suffix}"
        dest = self.root / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copy2(src, dest)
        meta = {
            "key": key,
            "sha256": digest,
            "size": dest.stat().st_size,
            "suffix": src.suffix,
            "original_name": src.name,
            "stored_at": _now(),
            "uri": f"file://{dest}",
            "backend": self.name,
            "durable": True,
        }
        self._index[key] = meta
        self._save_index()
        return meta

    def get(self, key: str, dest_path: Optional[str] = None) -> Dict[str, Any]:
        src = self.root / key
        if not src.exists():
            raise FileNotFoundError(f"Object not found: {key}")
        if dest_path:
            dest = Path(dest_path)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            path = str(dest.resolve())
        else:
            path = str(src.resolve())
        meta = dict(self._index.get(key, {}))
        meta.update({"key": key, "local_path": path, "backend": self.name})
        return meta

    def list(self, prefix: str = "") -> List[Dict[str, Any]]:
        return [v for k, v in self._index.items() if k.startswith(prefix)]

    def exists(self, key: str) -> bool:
        return (self.root / key).exists()


class S3ObjectStore(ObjectStore):
    """Optional S3-compatible store. Requires boto3 and ATOMIC_S3_BUCKET."""

    name = "s3"

    def __init__(self) -> None:
        try:
            import boto3  # type: ignore
        except ImportError as exc:
            raise RuntimeError("boto3 is required for S3 object storage") from exc
        self.bucket = os.environ["ATOMIC_S3_BUCKET"]
        self.prefix = os.environ.get("ATOMIC_S3_PREFIX", "atomictoolkit/")
        self.client = boto3.client("s3")

    def put(self, local_path: str, key: Optional[str] = None) -> Dict[str, Any]:
        src = Path(local_path).expanduser().resolve()
        if not src.exists():
            raise FileNotFoundError(local_path)
        digest = _sha256_file(src)
        key = key or f"{self.prefix}{digest[:2]}/{digest}{src.suffix}"
        self.client.upload_file(str(src), self.bucket, key)
        return {
            "key": key,
            "sha256": digest,
            "size": src.stat().st_size,
            "suffix": src.suffix,
            "original_name": src.name,
            "stored_at": _now(),
            "uri": f"s3://{self.bucket}/{key}",
            "backend": self.name,
            "durable": True,
        }

    def get(self, key: str, dest_path: Optional[str] = None) -> Dict[str, Any]:
        dest = Path(dest_path or f"/tmp/{Path(key).name}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        self.client.download_file(self.bucket, key, str(dest))
        return {"key": key, "local_path": str(dest.resolve()), "backend": self.name}

    def list(self, prefix: str = "") -> List[Dict[str, Any]]:
        full = f"{self.prefix}{prefix}" if not prefix.startswith(self.prefix) else prefix
        resp = self.client.list_objects_v2(Bucket=self.bucket, Prefix=full)
        return [{"key": o["Key"], "size": o["Size"]} for o in resp.get("Contents", [])]

    def exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except Exception:
            return False


def get_object_store(backend: str = "auto") -> ObjectStore:
    """Resolve an object store. 'auto' uses S3 when configured, else local."""
    backend = (backend or "auto").lower()
    if backend == "s3" or (backend == "auto" and os.environ.get("ATOMIC_S3_BUCKET")):
        try:
            return S3ObjectStore()
        except Exception:
            if backend == "s3":
                raise
    return LocalObjectStore()


def store_file(local_path: str, backend: str = "auto") -> Dict[str, Any]:
    """Convenience: put a file into the default store."""
    return get_object_store(backend).put(local_path)


def offload_if_large(local_path: str, threshold_bytes: int = 1_000_000, backend: str = "auto") -> Dict[str, Any]:
    """Store the file if it exceeds threshold; always return storage metadata."""
    p = Path(local_path)
    if not p.exists():
        return {"status": "missing", "path": local_path}
    size = p.stat().st_size
    if size >= threshold_bytes or os.environ.get("ATOMIC_ALWAYS_OFFLOAD") == "1":
        meta = store_file(local_path, backend=backend)
        meta["offloaded"] = True
        meta["status"] = "stored"
        return meta
    return {
        "status": "local_only",
        "offloaded": False,
        "path": str(p.resolve()),
        "size": size,
        "backend": "local",
    }
