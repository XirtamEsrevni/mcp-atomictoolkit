"""Background atomistic jobs that survive an agent disconnect.

Supports local (in-process) and external (Modal) backends.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, Optional
from uuid import uuid4

from mcp_atomictoolkit.jobs import STORE
from mcp_atomictoolkit.md_runner import run_md
from mcp_atomictoolkit.compute import get_backend
from mcp_atomictoolkit.workflows.job_provenance import build_job_provenance, save_job_provenance


def _render_step_cap() -> Optional[int]:
    explicit = os.environ.get("MEMORY_PROFILE", "").strip().lower()
    render = os.environ.get("RENDER", "").strip().lower() in {"1", "true", "yes", "on"}
    if explicit in {"full", "off", "disabled"}:
        return None
    if explicit in {"render", "lite", "free", "low"} or render or os.environ.get("RENDER_SERVICE_ID"):
        return 40
    return None


def steps_for_duration(duration_ps: float, timestep_fs: float) -> int:
    if duration_ps <= 0:
        raise ValueError("duration_ps must be positive")
    if timestep_fs <= 0:
        raise ValueError("timestep_fs must be positive")
    return max(1, int(round(duration_ps * 1000.0 / timestep_fs)))


def _job_outputs(job_id: str, output_trajectory_filepath: str) -> Dict[str, str]:
    root = Path(os.environ.get("JOBS_DIR", "jobs")) / job_id
    root.mkdir(parents=True, exist_ok=True)
    requested = Path(output_trajectory_filepath)
    name = requested.name if requested.name and requested.name != "md.extxyz" else "md.extxyz"
    return {
        "trajectory": str(root / name),
        "log": str(root / "md.log"),
        "summary": str(root / "md_summary.txt"),
        "provenance": str(root / "provenance.json"),
    }


def submit_md_job(
    input_filepath: str,
    input_format: Optional[str] = None,
    output_trajectory_filepath: str = "md.extxyz",
    calculator_name: str = "auto",
    integrator: str = "nvt",
    timestep_fs: float = 1.0,
    temperature_K: float = 300.0,
    steps: Optional[int] = None,
    duration_ps: Optional[float] = None,
    trajectory_interval: int = 10,
    pressure_GPa: float = 0.0,
    backend: str = "auto",
) -> Dict:
    """Start MD and return immediately with a job_id.

    backend: "local" | "modal" | "auto" (default auto = Modal if configured, else local).
    100 ps at 1 fs is 100000 steps. Poll get_job(job_id) from any later call.
    """
    try:
        if duration_ps is not None:
            requested_steps = steps_for_duration(duration_ps, timestep_fs)
        elif steps is not None:
            requested_steps = int(steps)
        else:
            requested_steps = 100
        if requested_steps < 1:
            raise ValueError("steps must be at least 1")

        # Local hosts still clamp; Modal ignores the Render cap.
        cap = _render_step_cap()
        applied_steps = requested_steps
        clamped = False
        if cap is not None and requested_steps > cap and backend.lower() != "modal":
            applied_steps = cap
            clamped = True

        job_id = uuid4().hex[:12]
        outputs = _job_outputs(job_id, output_trajectory_filepath)
        params = {
            "input_filepath": input_filepath,
            "calculator_name": calculator_name,
            "integrator": integrator,
            "timestep_fs": timestep_fs,
            "temperature_K": temperature_K,
            "requested_steps": requested_steps,
            "steps": applied_steps,
            "duration_ps": duration_ps,
            "clamped_for_host": clamped,
            "simulated_time_ps": applied_steps * timestep_fs / 1000.0,
            "outputs": outputs,
            "pressure_GPa": pressure_GPa,
            "trajectory_interval": trajectory_interval,
        }

        # Build and save provenance early.
        prov = build_job_provenance(
            job_kind="md",
            input_filepath=input_filepath,
            parameters=params,
            backend=backend,
        )
        save_job_provenance(prov, outputs["provenance"])
        params["provenance_path"] = outputs["provenance"]

        backend_impl = get_backend(backend)
        backend_info = backend_impl.submit("md", params, job_id)

        # Always write a local record so get_job / list_jobs work uniformly.
        record = {
            "job_id": job_id,
            "kind": "md",
            "status": backend_info.get("status", "queued"),
            "backend": backend_impl.name,
            "external_id": backend_info.get("external_id"),
            "progress": {"completed": 0, "total": applied_steps, "message": backend_info.get("message", "queued")},
            "params": params,
            "result": backend_info.get("result"),
            "error": backend_info.get("error"),
            "created_at": STORE._now() if hasattr(STORE, "_now") else None,
            "updated_at": None,
            "provenance": prov,
            "reconnect": {
                "tool": "get_job",
                "job_id": job_id,
                "note": "Call get_job with this job_id. Modal jobs survive MCP process restarts.",
            },
        }
        # Persist via the JobStore writer (re-using its path logic).
        STORE._write(record)

        # For local backend we still need to launch the thread via STORE.submit
        if backend_impl.name == "local":
            def _runner(bound_job_id, progress, should_stop):
                paths = _job_outputs(bound_job_id, output_trajectory_filepath)
                return run_md(
                    input_filepath=input_filepath,
                    input_format=input_format,
                    output_trajectory_filepath=paths["trajectory"],
                    log_filepath=paths["log"],
                    summary_filepath=paths["summary"],
                    calculator_name=calculator_name,
                    integrator=integrator,
                    timestep_fs=timestep_fs,
                    temperature_K=temperature_K,
                    steps=applied_steps,
                    trajectory_interval=max(1, trajectory_interval),
                    pressure_GPa=pressure_GPa,
                    progress_callback=lambda done, total: progress(
                        {"completed": done, "total": total, "message": f"{done}/{total} steps"}
                    ),
                    should_stop=should_stop,
                )

            # Overwrite with the real STORE record that starts the thread.
            record = STORE.submit("md", _runner, params=params, job_id=job_id)
            record["backend"] = "local"
            record["provenance"] = prov

        record["next_action"] = (
            f"Call get_job with job_id={job_id} until status is completed, failed, or cancelled. "
            f"Backend: {backend_impl.name}."
        )
        return record
    except Exception as exc:
        return {
            "status": "error",
            "error": {"type": exc.__class__.__name__, "message": str(exc)},
            "next_action": "Check input file exists and try again, or use a lighter calculator.",
        }


def get_job(job_id: str) -> Dict:
    try:
        record = STORE.get(job_id)
    except KeyError:
        return {
            "status": "error",
            "error": {"type": "KeyError", "message": f"Unknown job_id {job_id}."},
            "job_id": job_id,
        }

    backend_name = record.get("backend", "local")
    if backend_name == "modal" and record.get("external_id"):
        from mcp_atomictoolkit.compute.modal import ModalBackend
        try:
            remote = ModalBackend().status(job_id, record.get("external_id"))
            # Merge remote status into the local record for the caller.
            record["status"] = remote.get("status", record["status"])
            if remote.get("result"):
                record["result"] = remote["result"]
            if remote.get("progress"):
                record["progress"] = {**record.get("progress", {}), **remote["progress"]}
            if remote.get("error"):
                record["error"] = remote["error"]
            STORE._write(record)
        except Exception:
            pass  # keep the local record if Modal poll fails

    return record


def list_jobs(limit: int = 20) -> Dict:
    try:
        return {"jobs": STORE.list_jobs(limit=limit), "status": "ok"}
    except Exception as exc:
        return {
            "status": "error",
            "jobs": [],
            "error": {"type": exc.__class__.__name__, "message": str(exc)},
        }


def cancel_job(job_id: str) -> Dict:
    try:
        record = STORE.get(job_id)
    except KeyError:
        return {
            "status": "error",
            "error": {"type": "KeyError", "message": f"Unknown job_id {job_id}"},
            "job_id": job_id,
        }

    backend_name = record.get("backend", "local")
    if backend_name == "modal" and record.get("external_id"):
        from mcp_atomictoolkit.compute.modal import ModalBackend
        remote = ModalBackend().cancel(job_id, record.get("external_id"))
        record["status"] = remote.get("status", "cancel_requested")
        STORE._write(record)
        return record

    return STORE.request_cancel(job_id)
