"""Modal app for atomictoolkit long-running jobs.

Deploy once:

    modal deploy src/mcp_atomictoolkit/compute/modal_app.py

The function `run_atomistic_job` receives kind + params + job_id.
Input structures are expected to have been uploaded to the volume under
`/artifacts/<job_id>/input.*` by the client-side ModalBackend.

Artifacts (trajectories, etc.) are written back to the same volume path
and committed.
"""

from __future__ import annotations

import os
from pathlib import Path

import modal

APP_NAME = os.environ.get("ATOMIC_MODAL_APP", "atomictoolkit-jobs")
VOLUME_NAME = os.environ.get("ATOMIC_MODAL_VOLUME", "atomictoolkit-artifacts")

# Image that installs the atomictoolkit package itself so the real runners
# (md_runner, calculators, etc.) are available inside the container.
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("git")
    .pip_install(
        "ase>=3.24.0",
        "pymatgen>=2025.3.10",
        "matplotlib>=3.9.0",
        "numpy",
    )
    # Install the local package from the repo root at deploy time.
    # When deploying from a checkout this picks up the source.
    .pip_install_from_pyproject("pyproject.toml", extras=["modal"])
)

app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)


@app.function(
    image=image,
    volumes={"/artifacts": volume},
    timeout=60 * 60 * 12,  # 12 hours
    cpu=4,
    memory=8192,
    retries=1,
)
def run_atomistic_job(kind: str, params: dict, job_id: str) -> dict:
    """Remote entry point supporting md, neb, phonon."""
    job_dir = Path("/artifacts") / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    try:
        if kind == "md":
            from mcp_atomictoolkit.md_runner import run_md

            # Expect the input file to have been uploaded by the backend.
            input_path = params.get("remote_input_path") or str(job_dir / "input.extxyz")
            out_traj = str(job_dir / "md.extxyz")
            log_path = str(job_dir / "md.log")
            summary_path = str(job_dir / "md_summary.txt")

            result = run_md(
                input_filepath=input_path,
                input_format=params.get("input_format"),
                output_trajectory_filepath=out_traj,
                log_filepath=log_path,
                summary_filepath=summary_path,
                calculator_name=params.get("calculator_name", "emt"),
                integrator=params.get("integrator", "nvt"),
                timestep_fs=float(params.get("timestep_fs", 1.0)),
                temperature_K=float(params.get("temperature_K", 300.0)),
                steps=int(params.get("steps", 100)),
                trajectory_interval=max(1, int(params.get("trajectory_interval", 10))),
                pressure_GPa=float(params.get("pressure_GPa", 0.0)),
            )
            volume.commit()
            return {
                "status": "success",
                "job_id": job_id,
                "kind": kind,
                "trajectory": out_traj,
                "summary": result.as_dict() if hasattr(result, "as_dict") else result,
                "artifacts": [out_traj, log_path, summary_path],
            }

        if kind == "neb":
            # Placeholder – full NEB runner can be imported similarly once
            # the input images are uploaded.
            return {
                "status": "error",
                "message": "NEB on Modal is scaffolded; upload initial/final and call the real runner next.",
            }

        if kind == "phonon":
            return {
                "status": "error",
                "message": "Phonon on Modal is scaffolded; wire ASE Phonons next.",
            }

        return {"status": "error", "message": f"Unsupported kind: {kind}"}

    except Exception as exc:
        volume.commit()  # still persist any partial output
        return {
            "status": "error",
            "job_id": job_id,
            "kind": kind,
            "error": {"type": type(exc).__name__, "message": str(exc)},
        }


@app.local_entrypoint()
def main():
    print(f"Modal app '{APP_NAME}' ready.")
    print("Deploy with: modal deploy src/mcp_atomictoolkit/compute/modal_app.py")
