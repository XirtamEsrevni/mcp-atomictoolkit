---
name: durable-jobs
description: Submit, monitor, and reconnect to long-running jobs (MD, NEB, phonons) with provenance.
---

# Durable Jobs and Provenance

## Goal
Run long simulations that survive disconnects and inspect full provenance.

## Steps
1. Prepare input structure with `build_structure_workflow` or optimize first.
2. Submit with `submit_md_job`, `submit_neb_job`, or `submit_phonon_job` (use `backend="auto"` or `"modal"` when available).
3. Receive `job_id`. Poll with `get_job` until status is complete or failed.
4. Retrieve result artifacts (trajectory, log, summary) via download URLs.
5. For reconnect: call `list_jobs` or `get_job` with the saved `job_id` after a restart.
6. Inspect provenance fields returned by the job tools (calculator used, parameters, timestamps).

## Notes
- Local backend dies on process restart; use Modal for durability when credentials are present.
- Always store the `job_id` and input file hashes.
- Large outputs go to object storage paths when configured.

## Tools used
- `submit_md_job` / `submit_neb_job` / `submit_phonon_job`
- `get_job` / `list_jobs` / `cancel_job`
- `list_compute_backends`
