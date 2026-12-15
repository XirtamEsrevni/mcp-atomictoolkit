"""Modal app for atomictoolkit long-running jobs.

Deploy once:

    modal deploy src/mcp_atomictoolkit/compute/modal_app.py

The function `run_atomistic_job` receives kind + params + job_id.
Input structures are expected to have been uploaded to the volume under
`/artifacts/<job_id>/` by the client-side ModalBackend.

Artifacts (trajectories, DOS, etc.) are written back to the same volume path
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


def _run_md(params: dict, job_dir: Path) -> dict:
    from mcp_atomictoolkit.md_runner import run_md

    input_path = params.get("remote_input_filepath") or params.get("remote_input_path") or str(job_dir / "input.extxyz")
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
    return {
        "status": "success",
        "kind": "md",
        "trajectory": out_traj,
        "summary": result.as_dict() if hasattr(result, "as_dict") else result,
        "artifacts": [out_traj, log_path, summary_path],
    }


def _run_neb(params: dict, job_dir: Path) -> dict:
    """Run ASE NEB inside Modal. Expects remote_initial_filepath and remote_final_filepath."""
    from ase.io import read, write
    from ase.mep import NEB
    from ase.optimize import FIRE
    import numpy as np
    from mcp_atomictoolkit.calculators import resolve_calculator

    initial_path = params.get("remote_initial_filepath") or str(job_dir / "initial_filepath.extxyz")
    final_path = params.get("remote_final_filepath") or str(job_dir / "final_filepath.extxyz")
    n_images = int(params.get("n_images", 3))
    calculator_name = params.get("calculator_name", "emt")
    fmax = float(params.get("fmax", 0.1))
    max_steps = int(params.get("max_steps", 20))

    initial = read(initial_path)
    final = read(final_path)
    if len(initial) != len(final):
        raise ValueError("initial and final structures must have the same atom count")

    species = sorted(set(initial.get_chemical_symbols()))
    calculator, calculator_used, calculator_errors = resolve_calculator(calculator_name, species=species)

    images = [initial] + [initial.copy() for _ in range(n_images)] + [final]
    neb = NEB(images, method="improvedtangent", allow_shared_calculator=True)
    neb.interpolate(mic=True)
    for image in images:
        image.calc = calculator

    opt = FIRE(neb, logfile=str(job_dir / "neb.log"))
    opt.run(fmax=fmax, steps=max_steps)

    energies = [float(image.get_potential_energy()) for image in images]
    barrier = max(energies) - energies[0]
    traj = job_dir / "neb.traj"
    write(traj, images)

    return {
        "status": "success",
        "kind": "neb",
        "barrier_eV": barrier,
        "energies_eV": energies,
        "n_images": n_images,
        "trajectory": str(traj),
        "calculator_used": calculator_used,
        "artifacts": [str(traj), str(job_dir / "neb.log")],
    }


def _run_phonon(params: dict, job_dir: Path) -> dict:
    """Finite-displacement phonon DOS inside Modal."""
    from ase.io import read
    from ase.phonons import Phonons
    import numpy as np
    from mcp_atomictoolkit.calculators import resolve_calculator

    input_path = params.get("remote_input_filepath") or params.get("remote_input_path") or str(job_dir / "input.extxyz")
    supercell = tuple(params.get("supercell") or [1, 1, 1])
    kpts = tuple(params.get("kpts") or [2, 2, 2])
    delta = float(params.get("delta", 0.01))
    npts = int(params.get("npts", 50))
    calculator_name = params.get("calculator_name", "emt")

    atoms = read(input_path)
    species = sorted(set(atoms.get_chemical_symbols()))
    calculator, calculator_used, calculator_errors = resolve_calculator(calculator_name, species=species)

    phonons = Phonons(atoms, calculator, supercell=supercell, delta=delta, name=str(job_dir / "phonon"))
    phonons.run()
    phonons.read(acoustic=True)
    raw = phonons.get_dos(kpts=kpts)
    mode_energies = np.asarray(raw.get_energies(), dtype=float)
    grid = raw.sample_grid(npts=npts, width=1e-3)
    grid_omega = grid.get_energies()
    grid_dos = grid.get_weights()

    dos_path = job_dir / "phonon_dos.csv"
    rows = ["omega_eV,dos"]
    rows.extend(f"{float(w)},{float(d)}" for w, d in zip(grid_omega, grid_dos))
    dos_path.write_text("\n".join(rows), encoding="utf-8")

    return {
        "status": "success",
        "kind": "phonon",
        "n_modes": int(mode_energies.size),
        "omega_min_eV": float(np.min(mode_energies)),
        "omega_max_eV": float(np.max(mode_energies)),
        "dos_filepath": str(dos_path),
        "calculator_used": calculator_used,
        "artifacts": [str(dos_path)],
    }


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
            result = _run_md(params, job_dir)
        elif kind == "neb":
            result = _run_neb(params, job_dir)
        elif kind == "phonon":
            result = _run_phonon(params, job_dir)
        else:
            result = {"status": "error", "message": f"Unsupported kind: {kind}"}

        volume.commit()
        result["job_id"] = job_id
        return result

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
