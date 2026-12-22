---
name: mat-md-analysis
description: Run molecular dynamics and analyze trajectories
---

# MD and Analysis

## Optimize then MD
Use `relax_and_md_workflow` or separate `optimize_structure_workflow` + `run_md_workflow`.

Supported integrators: velocityverlet (NVE), langevin (NVT), nvt-berendsen, npt-berendsen.

## Analyze trajectory
Use `analyze_trajectory_workflow` for MSD, RDF, thermo trends.
Use `autocorrelation_workflow` for VACF and diffusion (Green-Kubo).

For long runs, use `submit_md_job` with backend="auto" or "modal".
