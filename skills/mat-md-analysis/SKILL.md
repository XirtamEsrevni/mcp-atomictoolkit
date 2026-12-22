---
name: mat-md-analysis
description: Run geometry optimization, molecular dynamics, and trajectory analysis (MSD, VACF, diffusion) with MCP Atomic Toolkit.
metadata:
  category: [materials]
  venv: []
---

# MD & Trajectory Analysis

## Goal
Relax a structure, run NVE/NVT/NPT MD, and extract thermodynamic and transport properties.

## Instructions

1. **Relax**:
   - Call `optimize_structure_workflow` (fmax, max_steps, constraints).
   - Or use `relax_and_md_workflow` to chain relaxation + MD.

2. **Run MD**:
   - Call `run_md_workflow` with `integrator` (`velocityverlet`/`nve`, `langevin`/`nvt-langevin`, `nvt`/`nvt-berendsen`, `npt`/`npt-berendsen`), `temperature_K`, `timestep_fs`, `steps`, optional `pressure_GPa`.
   - For long runs, prefer background: `submit_md_job` then poll with `get_job`.

3. **Analyze trajectory**:
   - Call `analyze_trajectory_workflow` for MSD, RDF, thermo trends.
   - Call `autocorrelation_workflow` for VACF and Green-Kubo diffusion.

4. **Additional properties**:
   - `estimate_elastic_workflow` for isotropic bulk modulus.
   - `submit_phonon_job` / `submit_phonopy_job` for phonons (optional phonopy).
   - `surface_energy_workflow`, `vacancy_formation_workflow`, NEB via `submit_neb_job`.

## Notes
- Every energy/MD result reports `calculator_requested`, `calculator_used`, `calculator_fallbacks`.
- Artifacts (traj, plots, csv) are downloadable.
- For production, use Modal backend for durable jobs (`backend="modal"`).
