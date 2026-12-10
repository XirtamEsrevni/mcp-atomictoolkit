"""Modal app for atomictoolkit long-running jobs.

Deploy once:

    modal deploy src/mcp_atomictoolkit/compute/modal_app.py

The deployed function `run_atomistic_job` receives a kind + params + job_id
and executes the corresponding workflow (currently MD). Artifacts are written
to a Modal Volume named by ATOMIC_MODAL_VOLUME (default: atomictoolkit-artifacts).
"""

from __future__ import annotations

import os
from pathlib import Path

import modal

APP_NAME = os.environ.get("ATOMIC_MODAL_APP", "atomictoolkit-jobs")
VOLUME_NAME = os.environ.get("ATOMIC_MODAL_VOLUME", "atomictoolkit-artifacts")

# Image that has ASE + the atomictoolkit package. For production you should
# build from the project's Dockerfile or a custom image that includes the code.
image = (
    modal.Image.debian_slim(python_version="3.11")
    .pip_install(
        "ase>=3.24.0",
        "pymatgen>=2025.3.10",
        "matplotlib>=3.9.0",
    )
    # In a real deploy you would ADD the source or use a custom image.
    # For the skeleton we rely on the caller mounting or the image already containing the package.
)

app = modal.App(APP_NAME)
volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)


@app.function(
    image=image,
    volumes={"/artifacts": volume},
    timeout=60 * 60 * 6,  # 6 hours
    cpu=2,
    memory=4096,
)
def run_atomistic_job(kind: str, params: dict, job_id: str) -> dict:
    """Remote entry point. Currently supports kind='md'."""
    out_dir = Path("/artifacts") / job_id
    out_dir.mkdir(parents=True, exist_ok=True)

    if kind == "md":
        # Minimal self-contained MD runner so the Modal image does not need the full package
        # at first. In production this should import from mcp_atomictoolkit.md_runner.
        from ase import Atoms
        from ase.io import read, write
        from ase.md.velocitydistribution import MaxwellBoltzmannDistribution
        from ase.md.verlet import VelocityVerlet
        from ase.md.langevin import Langevin
        from ase.md.npt import NPT
        from ase.units import fs, bar
        import numpy as np

        input_path = params.get("input_filepath")
        # For the skeleton we expect the structure to be passed as text or a remote path.
        # A production version would download the structure into the volume first.
        atoms = read(input_path) if input_path and Path(input_path).exists() else Atoms("Cu", positions=[[0, 0, 0]])

        calculator_name = params.get("calculator_name", "emt")
        if calculator_name == "emt":
            from ase.calculators.emt import EMT
            atoms.calc = EMT()
        else:
            # Fallback
            from ase.calculators.emt import EMT
            atoms.calc = EMT()

        temperature_K = float(params.get("temperature_K", 300.0))
        timestep_fs = float(params.get("timestep_fs", 1.0))
        steps = int(params.get("steps", 100))
        integrator = params.get("integrator", "nvt")

        MaxwellBoltzmannDistribution(atoms, temperature_K=temperature_K)

        traj_path = out_dir / "md.extxyz"
        if integrator in {"velocityverlet", "nve"}:
            dyn = VelocityVerlet(atoms, timestep_fs * fs)
        elif integrator in {"langevin", "nvt-langevin"}:
            dyn = Langevin(atoms, timestep_fs * fs, temperature_K=temperature_K, friction=0.01)
        else:
            # NVT Berendsen-like via NPT with large taup
            dyn = NPT(
                atoms,
                timestep_fs * fs,
                temperature_K=temperature_K,
                externalstress=0,
                ttime=25 * fs,
                pfactor=None,
            )

        def write_frame():
            write(traj_path, atoms, append=True)

        dyn.attach(write_frame, interval=max(1, int(params.get("trajectory_interval", 10))))
        dyn.run(steps)

        volume.commit()
        return {
            "status": "success",
            "job_id": job_id,
            "kind": kind,
            "trajectory": str(traj_path),
            "steps": steps,
            "calculator": calculator_name,
        }

    return {"status": "error", "message": f"Unsupported kind: {kind}"}


@app.local_entrypoint()
def main():
    print(f"Modal app '{APP_NAME}' ready. Deploy with: modal deploy {__file__}")
