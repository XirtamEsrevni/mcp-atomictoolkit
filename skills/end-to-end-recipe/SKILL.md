---
name: end-to-end-recipe
description: End-to-end atomistic loop — generate labeled data, fit a simple model, validate, and run MD.
---

# End-to-End Recipe: Data → Fit → Validate → MD

## Goal
Complete the practical loop an agent can run locally with EMT (no heavy MLIP required):

1. Generate a small labeled dataset
2. Fit an analytical potential
3. Validate energy/forces on held-out structures
4. Run a short MD with the fitted potential

## Steps
1. Call `list_workspace_capabilities_workflow` (or `get_agent_guidance`) first.
2. Generate data:
   - Preferred: `generate_lattice_scan_dataset` (formula="Cu", crystal_system="fcc", n_points=8).
   - Or manually build several structures with `build_structure_workflow` and label with `single_point_workflow`.
3. Note the manifest path and structure filepaths returned.
4. Fit:
   - `fit_lj_and_save` (or `fit_morse_and_save`) on one or more of the generated structures.
   - Or use `fit_simple_ridge` if available for a lightweight energy model.
5. Validate:
   - Run `single_point_workflow` on a held-out structure with the fitted calculator name.
   - Compare energy to the reference value from the dataset manifest.
6. Simulate:
   - `optimize_structure_workflow` then `run_md_workflow` (or `submit_md_job`) using the fitted calculator.
7. Analyze the trajectory with `analyze_trajectory_workflow`.

## Notes
- Works fully offline with EMT + analytical fits.
- Keep the dataset small (5–20 structures) so it finishes quickly on free hosts.
- Store the dataset manifest and fit JSON; both contain provenance (hashes, calculator, parameters).
- For long MD prefer `submit_md_job` + `get_job` and `backend="auto"`.

## Tools used
- `list_workspace_capabilities_workflow` / `get_agent_guidance` / `list_skills`
- `generate_lattice_scan_dataset` or `build_structure_workflow` + `single_point_workflow`
- `fit_lj_and_save` / `fit_morse_and_save` / `fit_simple_ridge`
- `optimize_structure_workflow` / `run_md_workflow` / `submit_md_job`
- `analyze_trajectory_workflow`
