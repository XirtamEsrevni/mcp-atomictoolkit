---
name: fitting-analytical
description: Fit simple analytical potentials (LJ, Morse, Buckingham) to structures or energy data and register them.
---

# Fitting Analytical Potentials

## Goal
Quickly fit and save analytical pair potentials for use as calculators or further refinement.

## Steps
1. Build or import a structure with `build_structure_workflow` or `import_structure_workflow`.
2. Optionally run single-point or short MD to generate reference energies if needed (tools return energies).
3. Call `fit_lj_and_save`, `fit_morse_and_save`, or `fit_buckingham_and_save` with the structure file.
4. The tool writes a JSON parameter file and returns the path.
5. Register the potential via `register_calculator_from_file` if desired for later use.
6. Validate by running `single_point_workflow` or short MD with the fitted calculator.

## Notes
- Works with default EMT for reference data on common metals.
- Outputs are file-based artifacts with download URLs.
- Provenance: record the input structure hash and fitting method in notes.

## Tools used
- `fit_lj_and_save`
- `fit_morse_and_save`
- `fit_buckingham_and_save`
- `register_calculator_from_file`
- `single_point_workflow`
