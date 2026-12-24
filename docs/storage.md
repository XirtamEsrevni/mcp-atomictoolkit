# Object Storage

## Current state
`workflows/object_storage.py` provides a local-filesystem helper:

- `local_artifact_uri(path)` — returns a `file://` URI
- `note_object_storage(path)` — returns a small dict with path, URI, backend, and durable flag

Large artifacts (trajectories, datasets, model JSON) are written to the local filesystem by default. The existing `/artifacts/...` download endpoint serves any registered file.

## Extension points
The helpers are intentionally thin so an S3-compatible or Modal Volume implementation can be dropped in later without changing tool signatures. When a remote backend is configured, `note_object_storage` can return a durable URI and the download endpoint can redirect or proxy.

## Provenance
Jobs and fits already attach provenance JSON (input SHA-256, parameters, timestamps, backend). See:

- `workflows/job_provenance.py`
- `workflows/fit_provenance.py`
- `workflows/dataset_provenance.py`

## Related
- `docs/compute.md`
- `docs/datasets.md`
- `docs/jobs.md`
