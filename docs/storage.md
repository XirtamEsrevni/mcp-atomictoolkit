# Object Storage

Artifacts that must survive process restarts (Render sleep, container recycle, separate MCP tool calls) are stored via the `ObjectStore` protocol in `src/mcp_atomictoolkit/storage/`.

## Backends
- **local** (default): filesystem directory + JSON index. Set `ATOMIC_OBJECT_STORE_DIR` (default `object_store/`). Content-addressed keys (SHA-256). Fully offline.
- **s3**: used automatically when `ATOMIC_S3_BUCKET` is set and `boto3` is installed. Compatible with R2, MinIO, AWS S3. Optional `ATOMIC_S3_PREFIX`.

## Tools
- `store_artifact(local_path)` — copy a file into durable storage, return key + sha256 + uri.
- `get_stored_artifact(key)` — retrieve it (optionally to a new local path).
- `list_stored_artifacts(prefix="")` — list stored objects.

## Auto-offload
`offload_if_large(path, threshold_bytes=1_000_000)` stores files above the threshold. Set `ATOMIC_ALWAYS_OFFLOAD=1` to store everything.

## Restart safety
The local index is a JSON file next to the objects. After a process restart the same keys resolve. S3 objects are inherently durable.

## Related
- `docs/compute.md`
- `docs/datasets.md`
- Existing artifact download endpoint still serves registered local files.
