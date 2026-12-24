"""One-call end-to-end recipe: generate → fit → validate → short MD.

Designed so agents on hosts with fragile intermediate files can still
complete a useful scientific loop in a single tool call.
"""

from __future__ import annotations

from typing import Any, Dict

from mcp_atomictoolkit.workflows.dataset_gen import generate_lattice_scan_dataset
from mcp_atomictoolkit.workflows.fit_simple_ridge import fit_simple_ridge
from mcp_atomictoolkit.workflows.core import single_point_workflow, run_md_workflow


def run_end_to_end_recipe(
    formula: str = "Cu",
    crystal_system: str = "fcc",
    n_points: int = 5,
    calculator_name: str = "auto",
    md_steps: int = 20,
) -> Dict[str, Any]:
    """Generate a small dataset, fit a ridge model, validate, and run short MD."""
    dataset = generate_lattice_scan_dataset(
        formula=formula,
        crystal_system=crystal_system,
        n_points=n_points,
        calculator_name=calculator_name,
        name=f"{formula.lower()}_recipe",
    )
    if dataset.get("status") != "ok" or not dataset.get("structures"):
        return {"status": "error", "stage": "dataset", "detail": dataset}

    paths = [s["filepath"] for s in dataset["structures"] if s.get("filepath")]
    energies = [s["energy"] for s in dataset["structures"] if s.get("energy") is not None]
    if len(paths) < 2 or len(energies) < 2:
        return {"status": "error", "stage": "dataset", "message": "not enough labeled structures", "dataset": dataset}

    # Hold out the last structure for validation
    train_paths, val_path = paths[:-1], paths[-1]
    train_e, val_e = energies[:-1], energies[-1]

    fit = fit_simple_ridge(
        input_paths=train_paths,
        reference_energies=train_e,
        name=f"{formula.lower()}_ridge",
        output_filepath=f"datasets/{formula.lower()}_ridge.json",
    )

    validation = single_point_workflow(
        input_filepath=val_path,
        calculator_name=calculator_name,
    )

    md = run_md_workflow(
        input_filepath=train_paths[0],
        calculator_name=calculator_name,
        steps=md_steps,
        temperature_K=300.0,
    )

    return {
        "status": "ok",
        "formula": formula,
        "dataset": {
            "manifest": dataset.get("manifest"),
            "n_structures": dataset.get("n_structures"),
            "provenance": dataset.get("provenance"),
        },
        "fit": {
            "name": fit.get("name"),
            "rmse": fit.get("rmse"),
            "output_filepath": fit.get("output_filepath"),
        },
        "validation": {
            "held_out": val_path,
            "reference_energy": val_e,
            "single_point": validation,
        },
        "md": md,
        "notes": "All intermediate files are returned with paths; store them via store_artifact for durability.",
    }
