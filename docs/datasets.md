# Datasets

## Overview
The toolkit can generate small labeled datasets (structures + energies) suitable for analytical fitting or lightweight ML models. Every dataset carries a provenance manifest.

## Generate a lattice-scan dataset
Call the MCP tool:

```
generate_lattice_scan_dataset(
  formula="Cu",
  crystal_system="fcc",
  lattice_min=3.5,
  lattice_max=4.5,
  n_points=8,
  calculator_name="auto"
)
```

This builds structures at different lattice constants, runs single-point calculations, and writes:

- `datasets/lattice_scan/struct_XX_aY.YYY.extxyz`
- `datasets/lattice_scan/manifest.json` (structures list + provenance)

Provenance includes calculator name, generation parameters, timestamps, and SHA-256 hashes of the structure files.

## Assess a dataset
```
assess_dataset(manifest_path="datasets/lattice_scan/manifest.json")
```

Returns energy min/max/mean/span and counts.

## Storage
Large datasets can be offloaded via the object-storage helpers in `workflows/object_storage.py` (local filesystem today; S3/Modal volume stubs can be added later). The existing artifact download endpoint serves any registered file.

## Versioning
Identical content produces the same content hash. Re-upload or re-generation of the same structures yields a matching SHA-256 in the manifest, so callers can detect no-change.

## Related
- Skills: `skills/dataset-generation/SKILL.md`
- Fitting tools consume the same structure files.
- Provenance helpers: `workflows/dataset_provenance.py`


## From an MD trajectory
```
generate_dataset_from_trajectory(
  trajectory_path="md.extxyz",
  stride=10,
  max_frames=20,
  calculator_name="auto",
  relabel=true
)
```
Samples frames, optionally re-labels with a calculator, and writes a provenance manifest. The parent trajectory path is recorded in the generation parameters.


## Assessment
`assess_dataset` returns energy min/max/mean/span, optional force magnitude stats, `manifest_sha256` (content hash for versioning), and a simple diversity signal (`diversity_energy_per_structure`). Identical manifest content yields the same hash.
