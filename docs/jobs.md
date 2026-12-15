# Background jobs

`run_md_workflow` blocks until MD finishes. A 100 ps run at 1 fs is 100000 steps and will outlive an agent turn.

## Local backend (default)

Use:

1. `submit_md_job` with `duration_ps=100` (or `steps`) and `backend="local"` (or `"auto"` when Modal is not configured). It returns `job_id` immediately.
2. Disconnect.
3. `get_job` with that `job_id` from any later MCP session on the same server process.
4. `cancel_job` stops between chunks (default 20 steps).

Jobs are JSON files under `JOBS_DIR` (default `jobs/`). They survive a new HTTP connection. They do not survive a Render sleep or a process restart, because the worker thread dies with the process.

On Render (`RENDER=true` or `MEMORY_PROFILE=render`) MD jobs are clamped to 40 steps so the 512 MB dyno is not killed. The job record says `clamped_for_host: true`. A 100 ps run needs a full-profile host or the Modal backend.

## Modal backend (durable / scalable)

Set `backend="modal"` (or leave `"auto"` when Modal credentials are present).

Requirements:

- `pip install -e '.[modal]'`
- Modal token: `modal token set` or `MODAL_TOKEN_ID` / `MODAL_TOKEN_SECRET`
- Deploy the app once (the image installs the package from pyproject.toml):

```bash
modal deploy src/mcp_atomictoolkit/compute/modal_app.py
```

Modal jobs:

- Survive MCP process restarts / host sleep.
- Are not subject to the Render step clamp.
- Automatically upload input structures to the Modal Volume before spawn
  (supports `input_filepath` for MD/phonons and `initial_filepath` / `final_filepath` for NEB).
- Write artifacts (trajectory, log, DOS, etc.) back to the volume under `/artifacts/<job_id>/`.
- Are polled via `get_job` which queries the Modal FunctionCall.

Supported kinds on Modal:

- `md` — molecular dynamics (full runner)
- `neb` — nudged elastic band (ASE NEB + FIRE)
- `phonon` — finite-displacement phonon DOS (ASE Phonons)

Environment variables:

- `ATOMIC_MODAL_APP` (default `atomictoolkit-jobs`)
- `ATOMIC_MODAL_VOLUME` (default `atomictoolkit-artifacts`)

### Lattice backend (stub)

`backend="lattice"` is recognized and returns a clear NotImplemented error.
Implement the gpuctl / API client in `src/mcp_atomictoolkit/compute/lattice.py` to enable it.

## Other job kinds

NEB and phonon jobs currently always use the local backend when called via their dedicated tools.
They can be routed to Modal by using the lower-level backend path or by extending the tool wrappers
(see `submit_md_job` for the pattern).

List available backends with the `list_compute_backends` tool.
