# Quick Fitting

## Analytical fits
Existing tools:

- `fit_lj_and_save`
- `fit_morse_and_save`
- `fit_buckingham_and_save`

Each accepts a structure (or set of structures for LJ), reports parameters, and writes a JSON artifact that includes provenance (input SHA-256, method, timestamp, parameters).

## Simple ML fit
`fit_simple_ridge` fits a ridge regression of energy on volume and atom count:

```
fit_simple_ridge(
  input_paths=["datasets/lattice_scan/struct_00_a3.500.extxyz", ...],
  reference_energies=[-3.5, -3.6, ...],
  name="cu_ridge"
)
```

Returns RMSE, weights, and a provenance-bearing JSON. The model is registered under `name` for later single-point style evaluation.

## Provenance
All fits use `workflows/fit_provenance.py`. The output JSON contains both parameters and a provenance object (input file hash, method, timestamp, notes).

## Related
- Dataset generation: `docs/datasets.md` and `generate_lattice_scan_dataset`
- Skills: `skills/fitting-analytical/SKILL.md`


## Residuals
`fit_simple_ridge` now writes a residual scatter plot (`*_residuals.png`) next to the JSON when matplotlib is available.
