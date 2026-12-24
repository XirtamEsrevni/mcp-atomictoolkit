---
name: dataset-generation
description: Generate, label, and save datasets of structures with provenance for fitting or training.
---

# Dataset Generation with Provenance

## Goal
Create a small labeled dataset of structures (energies, forces) suitable for analytical fitting or simple ML models.

## Steps
1. Prefer the ready workflow `generate_lattice_scan_dataset` (in workflows/dataset_gen.py) for a quick lattice-constant scan + single-points + manifest.
2. Or manually: Build multiple structures with `build_structure_workflow` (vary lattice constant, formula, or defects via `manipulate_structure_workflow`).
3. For each, run `single_point_workflow` or short `run_md_workflow` to obtain energies/forces. Prefer `calculator_name="auto"` or EMT.
4. Collect the output file paths.
5. Use the provenance helpers in `workflows/dataset_provenance.py` to build a manifest with SHA-256 of inputs and calculator used.
6. Save a JSON manifest via `save_dataset_manifest`.
7. Optionally fit an analytical potential on the set with the fitting tools (now with provenance).

## Notes
- Start small (5-20 structures) with EMT so it runs anywhere.
- Store both structure files and the manifest; use download URLs from tools.
- Record generation parameters (strains, temperatures, etc.) for reproducibility.
- Provenance is automatically attached on fit_*_and_save and submit_md_job.

## Tools used
- `generate_lattice_scan_dataset` (workflow)
- `build_structure_workflow`
- `manipulate_structure_workflow`
- `single_point_workflow`
- `run_md_workflow`
- fitting tools (`fit_lj_and_save`, etc.)
