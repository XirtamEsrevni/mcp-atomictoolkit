---
name: dataset-generation
description: Generate, label, and save datasets of structures with provenance for fitting or training.
---

# Dataset Generation with Provenance

## Goal
Create a small labeled dataset of structures (energies, forces) suitable for analytical fitting or simple ML models.

## Steps
1. Build multiple structures with `build_structure_workflow` (vary lattice constant, formula, or defects via `manipulate_structure_workflow`).
2. For each, run `single_point_workflow` or short `run_md_workflow` to obtain energies/forces. Prefer `calculator_name="auto"` or EMT.
3. Collect the output file paths.
4. Use the provenance helpers in `workflows/dataset_provenance.py` (or record manually) to build a manifest with SHA-256 of inputs and calculator used.
5. Save a JSON manifest via `save_dataset_manifest` or equivalent.
6. Optionally fit an analytical potential on the set with the fitting tools.

## Notes
- Start small (5-20 structures) with EMT so it runs anywhere.
- Store both structure files and the manifest; use download URLs from tools.
- Record generation parameters (strains, temperatures, etc.) for reproducibility.

## Tools used
- `build_structure_workflow`
- `manipulate_structure_workflow`
- `single_point_workflow`
- `run_md_workflow`
- fitting tools (`fit_lj_and_save`, etc.)
