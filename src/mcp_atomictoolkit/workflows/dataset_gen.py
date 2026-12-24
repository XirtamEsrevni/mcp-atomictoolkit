"""Simple dataset generation: vary lattice constants and single-point label.

Produces a list of structure paths + energies suitable for fitting.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from mcp_atomictoolkit.workflows.core import build_structure_workflow, single_point_workflow
from mcp_atomictoolkit.workflows.dataset_provenance import build_dataset_provenance, save_dataset_manifest


def generate_lattice_scan_dataset(
    formula: str = "Cu",
    crystal_system: str = "fcc",
    lattice_min: float = 3.5,
    lattice_max: float = 4.5,
    n_points: int = 5,
    calculator_name: str = "auto",
    output_dir: str = "datasets/lattice_scan",
    name: str = "lattice_scan",
) -> Dict[str, Any]:
    """Generate structures at different lattice constants and label energies."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    step = (lattice_max - lattice_min) / max(1, n_points - 1)
    structures: List[Dict[str, Any]] = []
    source_files: List[str] = []

    for i in range(n_points):
        a = lattice_min + i * step
        fname = out / f"struct_{i:02d}_a{a:.3f}.extxyz"
        build = build_structure_workflow(
            formula=formula,
            structure_type="bulk",
            crystal_system=crystal_system,
            lattice_constant=a,
            output_filepath=str(fname),
        )
        if build.get("status") == "error":
            continue
        sp = single_point_workflow(
            input_filepath=str(fname),
            calculator_name=calculator_name,
        )
        energy = None
        if isinstance(sp, dict):
            energy = sp.get("energy") or (sp.get("result") or {}).get("energy")
        structures.append({
            "filepath": str(fname),
            "lattice_constant": a,
            "energy": energy,
            "build_status": build.get("status"),
        })
        source_files.append(str(fname))

    prov = build_dataset_provenance(
        name=name,
        source_files=source_files,
        calculator_name=calculator_name,
        generation_params={
            "formula": formula,
            "crystal_system": crystal_system,
            "lattice_min": lattice_min,
            "lattice_max": lattice_max,
            "n_points": n_points,
        },
        notes="lattice scan single-points",
    )
    manifest_path = out / "manifest.json"
    save_dataset_manifest(structures, prov, str(manifest_path))

    return {
        "status": "ok",
        "name": name,
        "n_structures": len(structures),
        "manifest": str(manifest_path.absolute()),
        "structures": structures,
        "provenance": prov,
    }


def assess_dataset(manifest_path: str) -> Dict[str, Any]:
    """Return basic statistics for a dataset manifest.

    Expects a JSON file produced by generate_lattice_scan_dataset (or compatible).
    """
    import json
    path = Path(manifest_path)
    if not path.exists():
        return {"status": "error", "message": f"manifest not found: {manifest_path}"}
    data = json.loads(path.read_text())
    structures = data.get("structures") or data.get("entries") or []
    energies = [s.get("energy") for s in structures if s.get("energy") is not None]
    energies = [float(e) for e in energies]
    if not energies:
        return {"status": "ok", "n_structures": len(structures), "n_labeled": 0, "note": "no energies found"}
    return {
        "status": "ok",
        "n_structures": len(structures),
        "n_labeled": len(energies),
        "energy_min": min(energies),
        "energy_max": max(energies),
        "energy_mean": sum(energies) / len(energies),
        "energy_span": max(energies) - min(energies),
        "manifest": str(path.absolute()),
    }
