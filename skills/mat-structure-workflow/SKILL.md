---
name: mat-structure-workflow
description: Build, import, edit, and analyze atomic structures using MCP Atomic Toolkit tools.
metadata:
  category: [materials]
  venv: []
---

# Structure Building & Analysis

## Goal
Create or load a structure, apply edits/defects, and compute basic properties (RDF, coordination, etc.).

## Instructions

1. **Build a structure** (or import):
   - Call `build_structure_workflow` with `structure_type` (`bulk`, `surface`, `molecule`, `supercell`, `amorphous`, `liquid`, `bicrystal`, `polycrystal`), `formula` or `element`, lattice parameters, etc.
   - Or `import_structure_workflow` with `contents` (xyz/cif/POSCAR text) and `input_format`.

2. **Manipulate**:
   - Call `manipulate_structure_workflow` with `operation` (`rotate`, `translate`, `strain`, `supercell`, `wrap`, `vacancy`, `substitute`, `interstitial`) and appropriate `operation_kwargs`.

3. **Analyze**:
   - Call `analyze_structure_workflow` for RDF, coordination numbers, etc.
   - Or `write_structure_workflow` to export to xyz/cif/poscar.

4. **Optimize if needed**:
   - Call `optimize_structure_workflow` (or `relax_and_md_workflow` for chained MD).

## Tool Notes
- All responses include artifact metadata and download URLs.
- Calculator auto-selection: kim → orb → nequix → EMT (Al/Cu/Ag/Au/Ni/Pd/Pt).
- Constraints supported in optimization (`fixed_atoms`, `fixed_bonds`, `fixed_cell`).
