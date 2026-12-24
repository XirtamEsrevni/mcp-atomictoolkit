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
    """Return energy/force stats, content hash, and a simple diversity signal."""
    import hashlib
    import json
    path = Path(manifest_path)
    if not path.exists():
        return {"status": "error", "message": f"manifest not found: {manifest_path}"}
    raw = path.read_text()
    digest = hashlib.sha256(raw.encode()).hexdigest()
    data = json.loads(raw)
    structures = data.get("structures") or data.get("entries") or []
    energies = [float(s["energy"]) for s in structures if s.get("energy") is not None]
    forces = []
    for s in structures:
        f = s.get("forces") or s.get("max_force")
        if isinstance(f, (int, float)):
            forces.append(float(f))
        elif isinstance(f, list) and f and isinstance(f[0], (int, float)):
            forces.append(max(abs(x) for x in f))
    out: Dict[str, Any] = {
        "status": "ok",
        "n_structures": len(structures),
        "n_labeled": len(energies),
        "manifest": str(path.absolute()),
        "manifest_sha256": digest,
    }
    if energies:
        out.update({
            "energy_min": min(energies),
            "energy_max": max(energies),
            "energy_mean": sum(energies) / len(energies),
            "energy_span": max(energies) - min(energies),
            "diversity_energy_per_structure": (max(energies) - min(energies)) / max(1, len(energies)),
        })
    else:
        out["note"] = "no energies found"
    if forces:
        out.update({
            "force_max": max(forces),
            "force_mean": sum(forces) / len(forces),
            "n_with_forces": len(forces),
        })
    return out



def generate_strained_dataset(
    formula: str = "Cu",
    crystal_system: str = "fcc",
    lattice_constant: float = 3.6,
    strain_min: float = -0.02,
    strain_max: float = 0.02,
    n_points: int = 5,
    calculator_name: str = "auto",
    output_dir: str = "datasets/strained",
    name: str = "strained",
) -> Dict[str, Any]:
    """Generate isotropically strained copies of a bulk structure and label them."""
    from mcp_atomictoolkit.workflows.core import build_structure_workflow, manipulate_structure_workflow, single_point_workflow
    from mcp_atomictoolkit.workflows.dataset_provenance import build_dataset_provenance, save_dataset_manifest

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    base = out / "base.extxyz"
    build = build_structure_workflow(
        formula=formula,
        structure_type="bulk",
        crystal_system=crystal_system,
        lattice_constant=lattice_constant,
        output_filepath=str(base),
    )
    if build.get("status") == "error":
        return {"status": "error", "stage": "build", "detail": build}

    step = (strain_max - strain_min) / max(1, n_points - 1)
    structures = []
    source_files = []
    for i in range(n_points):
        s = strain_min + i * step
        fname = out / f"strain_{i:02d}_{s:+.4f}.extxyz"
        manip = manipulate_structure_workflow(
            input_filepath=str(base),
            operation="strain",
            strain=s,
            output_filepath=str(fname),
        )
        if manip.get("status") == "error":
            continue
        sp = single_point_workflow(input_filepath=str(fname), calculator_name=calculator_name)
        energy = None
        if isinstance(sp, dict):
            energy = sp.get("energy") or (sp.get("result") or {}).get("energy")
        structures.append({"filepath": str(fname), "strain": s, "energy": energy})
        source_files.append(str(fname))

    prov = build_dataset_provenance(
        name=name,
        source_files=source_files,
        calculator_name=calculator_name,
        generation_params={
            "formula": formula,
            "strain_min": strain_min,
            "strain_max": strain_max,
            "n_points": n_points,
        },
        notes="isotropic strain scan",
    )
    manifest = out / "manifest.json"
    save_dataset_manifest(structures, prov, str(manifest))
    return {"status": "ok", "name": name, "n_structures": len(structures), "manifest": str(manifest), "structures": structures, "provenance": prov}


def generate_vacancy_dataset(
    formula: str = "Cu",
    crystal_system: str = "fcc",
    lattice_constant: float = 3.6,
    supercell: int = 2,
    calculator_name: str = "auto",
    output_dir: str = "datasets/vacancy",
    name: str = "vacancy",
) -> Dict[str, Any]:
    """Build a supercell, remove one atom (vacancy), and label both perfect and defective cells."""
    from mcp_atomictoolkit.workflows.core import build_structure_workflow, manipulate_structure_workflow, single_point_workflow
    from mcp_atomictoolkit.workflows.dataset_provenance import build_dataset_provenance, save_dataset_manifest

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    perfect = out / "perfect.extxyz"
    build_structure_workflow(
        formula=formula,
        structure_type="bulk",
        crystal_system=crystal_system,
        lattice_constant=lattice_constant,
        output_filepath=str(perfect),
    )
    # simple supercell via manipulate if supported; otherwise label the primitive
    sc = out / "supercell.extxyz"
    manipulate_structure_workflow(
        input_filepath=str(perfect),
        operation="supercell",
        supercell=[supercell, supercell, supercell],
        output_filepath=str(sc),
    )
    vac = out / "vacancy.extxyz"
    manipulate_structure_workflow(
        input_filepath=str(sc if sc.exists() else perfect),
        operation="vacancy",
        output_filepath=str(vac),
    )

    structures = []
    source_files = []
    for label, path in (("perfect", perfect), ("supercell", sc), ("vacancy", vac)):
        if not path.exists():
            continue
        sp = single_point_workflow(input_filepath=str(path), calculator_name=calculator_name)
        energy = sp.get("energy") if isinstance(sp, dict) else None
        structures.append({"filepath": str(path), "label": label, "energy": energy})
        source_files.append(str(path))

    prov = build_dataset_provenance(
        name=name,
        source_files=source_files,
        calculator_name=calculator_name,
        generation_params={"formula": formula, "supercell": supercell},
        notes="perfect + vacancy",
    )
    manifest = out / "manifest.json"
    save_dataset_manifest(structures, prov, str(manifest))
    return {"status": "ok", "name": name, "n_structures": len(structures), "manifest": str(manifest), "structures": structures, "provenance": prov}


def curate_dataset(
    manifest_path: str,
    energy_min: float | None = None,
    energy_max: float | None = None,
    output_path: str = "datasets/curated/manifest.json",
) -> Dict[str, Any]:
    """Filter a dataset manifest by energy window and write a new version."""
    import json
    src = Path(manifest_path)
    if not src.exists():
        return {"status": "error", "message": "manifest not found"}
    data = json.loads(src.read_text())
    structures = data.get("structures") or []
    kept = []
    for s in structures:
        e = s.get("energy")
        if e is None:
            continue
        if energy_min is not None and e < energy_min:
            continue
        if energy_max is not None and e > energy_max:
            continue
        kept.append(s)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {"structures": kept, "parent_manifest": str(src.absolute()), "filter": {"energy_min": energy_min, "energy_max": energy_max}}
    out.write_text(json.dumps(payload, indent=2))
    return {"status": "ok", "n_kept": len(kept), "n_original": len(structures), "manifest": str(out.absolute())}


def generate_dataset_from_trajectory(
    trajectory_path: str,
    stride: int = 10,
    max_frames: int = 20,
    calculator_name: str = "auto",
    relabel: bool = True,
    output_dir: str = "datasets/from_traj",
    name: str = "from_traj",
) -> Dict[str, Any]:
    """Sample frames from a trajectory, optionally re-label, and write a dataset manifest."""
    from ase.io import read, write
    from mcp_atomictoolkit.workflows.core import single_point_workflow
    from mcp_atomictoolkit.workflows.dataset_provenance import build_dataset_provenance, save_dataset_manifest

    frames = read(trajectory_path, index=":")
    if not isinstance(frames, list):
        frames = [frames]
    selected = frames[:: max(1, stride)][:max_frames]
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    structures = []
    source_files = []
    for i, atoms in enumerate(selected):
        fname = out / f"frame_{i:03d}.extxyz"
        write(str(fname), atoms)
        energy = None
        if relabel:
            sp = single_point_workflow(input_filepath=str(fname), calculator_name=calculator_name)
            if isinstance(sp, dict):
                energy = sp.get("energy") or (sp.get("result") or {}).get("energy")
        else:
            try:
                energy = float(atoms.get_potential_energy())
            except Exception:
                energy = None
        structures.append({"filepath": str(fname), "frame_index": i * stride, "energy": energy})
        source_files.append(str(fname))

    prov = build_dataset_provenance(
        name=name,
        source_files=source_files,
        calculator_name=calculator_name,
        generation_params={"trajectory": trajectory_path, "stride": stride, "max_frames": max_frames, "relabel": relabel},
        notes="sampled from MD trajectory",
    )
    manifest = out / "manifest.json"
    save_dataset_manifest(structures, prov, str(manifest))
    return {
        "status": "ok",
        "name": name,
        "n_frames": len(structures),
        "manifest": str(manifest.absolute()),
        "structures": structures,
        "provenance": prov,
    }
