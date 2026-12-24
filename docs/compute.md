# Compute Backends

## Overview
Long-running jobs (MD, NEB, phonons) can run on pluggable backends. The protocol is defined in `src/mcp_atomictoolkit/compute/`.

## Available backends
- **local** (`LocalBackend`): in-process threads via the existing JobStore. Fast to start; dies on process restart.
- **modal** (`ModalBackend`): optional serverless offload. Requires the `modal` package + credentials and a deployed app (`modal deploy src/mcp_atomictoolkit/compute/modal_app.py`). Artifacts land on a Modal Volume.
- **lattice** (`LatticeBackend`): stub that returns NotImplemented until a concrete client is added.

## Selection
Tools such as `submit_md_job` accept `backend="auto" | "local" | "modal"`.

- `auto` prefers Modal when the package and token are present, otherwise local.
- Call `list_compute_backends` to see what is available and which `auto` would select.

## Reconnect
Job records store the external ID (Modal FunctionCall object id when applicable). `get_job` polls the backend. Local jobs are lost on restart; Modal jobs survive.

## Related
- `docs/jobs.md`
- `docs/async-worker-paradigm.md`
- Skills: `skills/durable-jobs/SKILL.md`


## One-command Modal enablement
```bash
pip install modal
modal token set          # or set MODAL_TOKEN_ID / MODAL_TOKEN_SECRET
modal deploy src/mcp_atomictoolkit/compute/modal_app.py
```
Then call tools with `backend="modal"` or `"auto"`. Check readiness with `describe_job_limits` or `list_compute_backends`.

## Free-tier limits
Set `ATOMIC_FREE_TIER=1` (or run on Render) to clamp MD steps (default max 40). The clamp is reported by `describe_job_limits` so agents can choose Modal or reduce scope.
