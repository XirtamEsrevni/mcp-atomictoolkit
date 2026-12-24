"""Register optional atomistic recipe tools onto an existing FastMCP server."""

from __future__ import annotations

import asyncio
from typing import Callable, Dict, List, Optional


from mcp_atomictoolkit.calculators import DEFAULT_CALCULATOR_NAME
from mcp_atomictoolkit.discovery_calculators import list_discovery_calculators
from mcp_atomictoolkit.workflows.recipes import (
    add_adsorbate_workflow,
    convert_structure_workflow,
    equation_of_state_workflow,
    standardize_cell_workflow,
    vacancy_formation_workflow,
)
from mcp_atomictoolkit.workflows.job_workflows import (
    cancel_job,
    get_job,
    list_jobs,
    submit_md_job,
)
from mcp_atomictoolkit.workflows.surface import surface_energy_workflow
from mcp_atomictoolkit.workflows.neb import submit_neb_job
from mcp_atomictoolkit.workflows.phonons import submit_phonon_job
from mcp_atomictoolkit.workflows.phonon_bands import submit_phonon_bands_job
from mcp_atomictoolkit.workflows.fit_lj import fit_lj_and_save
from mcp_atomictoolkit.workflows.fit_morse import fit_morse_and_save
from mcp_atomictoolkit.workflows.fit_buckingham import fit_buckingham_and_save
from mcp_atomictoolkit.analysis.thermodynamics import trajectory_thermodynamics
from mcp_atomictoolkit.analysis.comparison import structure_rmsd
from mcp_atomictoolkit.analysis.lite_isf import lite_intermediate_scattering
from mcp_atomictoolkit.io_handlers import export_lammps_data
from mcp_atomictoolkit.workflows.batch import batch_single_point
from mcp_atomictoolkit.analysis.coordination import coordination_analysis
from mcp_atomictoolkit.workflows.constraints import apply_fixed_atoms
from mcp_atomictoolkit.workflows.substitute import substitute_atom
from mcp_atomictoolkit.workflows.batch_optimize import batch_optimize
from mcp_atomictoolkit.workflows.phonopy_job import submit_phonopy_job, submit_phonopy_bands_job
from mcp_atomictoolkit.workflows.dynasor import submit_dynasor_job
from mcp_atomictoolkit.catalog import (
    list_catalog_entries,
    register_catalog_entry,
    remove_catalog_entry,
)
from mcp_atomictoolkit.workflows.elastic import compute_elastic_tensor
from mcp_atomictoolkit.calculator_registry import register_calculator_from_file, list_registered

_REGISTERED = False


def register_extra_tools(mcp, run_tool: Callable[..., Dict]) -> None:
    """Attach recipe and job tools to `mcp` once."""
    global _REGISTERED
    if _REGISTERED:
        return


    @mcp.tool()
    async def list_tools_catalog() -> Dict:
        """Return the full tool catalog with short descriptions for agent discovery."""
        from mcp_atomictoolkit.http_app import TOOL_NAMES
        descriptions = {
            "list_workspace_capabilities_workflow": "Report available calculators, integrators, and structure operations.",
            "list_discovery_calculators_workflow": "List Matbench Discovery MLIPs (requires [discovery] extra).",
            "list_xnn_models_workflow": "List available MolSSI xnn foundation models (requires [xnn] extra).",
            "describe_calculator_status_workflow": "Probe emt/lj/morse/kim/orb/nequix/xnn and report which are importable.",
            "build_structure_workflow": "Build common crystals, molecules, or surfaces from ASE.",
            "optimize_structure_workflow": "Relax a structure with the selected calculator.",
            "single_point_workflow": "Compute energy and forces for a fixed structure.",
            "estimate_elastic_workflow": "Estimate bulk modulus from isotropic strains.",
            "equation_of_state_workflow": "Fit an equation of state and report volume/energy.",
            "vacancy_formation_workflow": "Compute vacancy formation energy.",
            "surface_energy_workflow": "Compute surface energy for a slab.",
            "submit_md_job": "Submit a molecular dynamics job (poll with get_job).",
            "submit_phonopy_job": "Submit a phonopy DOS job (requires phonopy).",
            "submit_phonopy_bands_job": "Submit a phonopy band structure + thermal properties job.",
            "submit_neb_job": "Submit a nudged elastic band job.",
            "get_job": "Poll a background job by id.",
            "list_jobs": "List recent background jobs.",
            "cancel_job": "Cancel a running background job.",
            "list_catalog_entries": "List saved potential or structure catalog entries.",
            "list_registered_calculators": "List calculators registered in the local registry.",
            "get_agent_guidance": "Return self-contained setup and operating instructions for agents.",
            "list_skills": "List available SKILL.md tutorials for agent-friendly workflows.",
            "store_artifact": "Copy a file into durable object storage.",
            "get_stored_artifact": "Retrieve a stored artifact by key.",
            "list_stored_artifacts": "List objects in durable storage.",
            "run_end_to_end_recipe": "One-call generate → fit → validate → short MD.",
            "generate_lattice_scan_dataset": "Generate a labeled lattice-scan dataset with provenance.",
            "assess_dataset": "Return energy statistics for a dataset manifest.",
            "fit_simple_ridge": "Fit a lightweight ridge energy model and register it.",
        }
        return {
            "tools": [
                {"name": name, "description": descriptions.get(name, name)}
                for name in TOOL_NAMES
            ],
            "count": len(TOOL_NAMES),
        }


    @mcp.tool()

    async def get_agent_guidance() -> Dict:
        """Return self-contained setup and operating instructions for agents.

        Always call this (or list_workspace_capabilities_workflow) first.
        Returns connection methods, mandatory first steps, preferred tool order,
        artifact rules, and error-handling guidance.
        """
        return {
            "status": "ok",
            "guidance": {
                "mandatory_first_call": "list_workspace_capabilities_workflow",
                "preferred_order": [
                    "list_workspace_capabilities_workflow",
                    "build_structure_workflow or import_structure_workflow",
                    "manipulate_structure_workflow / analyze_structure_workflow",
                    "optimize_structure_workflow / single_point_workflow",
                    "run_md_workflow or submit_md_job + get_job",
                    "analyze_trajectory_workflow / autocorrelation_workflow",
                    "run_end_to_end_recipe (single-call alternative)"
                ],
                "artifact_rules": "Use download_url fields. Do not request binary content in the tool result.",
                "error_rules": "Follow the hints list and next_action. Adjust arguments and retry the same tool.",
                "calculator_preference": "Prefer calculator_name='auto'",
                "long_jobs": "Prefer submit_*_job tools for MD/NEB/phonons, then poll with get_job.",
                "connection_methods": {
                    "demo_http": "https://mcp-atomictoolkit-zlf0.onrender.com/mcp",
                    "docker": "docker run -p 8000:8000 ghcr.io/xirtamesrevni/mcp-atomictoolkit:latest",
                    "local_stdio": "python -m mcp_atomictoolkit.mcp_server"
                }
            },
            "readme_section": "See ## For Agents in the repository README for copy-paste client configs."
        }

    @mcp.tool()
    async def list_skills() -> Dict:
        """List available SKILL.md tutorials for agent-friendly workflows."""
        from pathlib import Path
        skills_dir = Path(__file__).resolve().parent.parent.parent / "skills"
        skills = []
        if skills_dir.exists():
            for skill_path in skills_dir.rglob("SKILL.md"):
                skills.append({
                    "name": skill_path.parent.name,
                    "path": str(skill_path.relative_to(skills_dir.parent))
                })
        return {"skills": skills, "count": len(skills)}


    @mcp.tool()
    async def list_discovery_calculators_workflow() -> Dict:
        """List Matbench Discovery calculator registry keys and import status.

        Does not import torch or matbench-discovery. Safe on hosts without the discovery extra.
        """
        return run_tool(
            "list_discovery_calculators_workflow",
            list_discovery_calculators,
        )

    
    @mcp.tool()
    async def list_xnn_models_workflow() -> Dict:
        """List available MolSSI xnn foundation models (requires optional [xnn] extra)."""
        from mcp_atomictoolkit.calculators import list_xnn_models
        return list_xnn_models()

    @mcp.tool(output_schema=None)
    async def submit_phonopy_bands_job(
        input_filepath: str,
        calculator_name: str = "emt",
        supercell: Optional[List[int]] = None,
        displacement: float = 0.01,
        npoints: int = 51,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Submit a phonopy band structure and thermal properties job.

        Requires phonopy. Disabled on Render. Returns job_id; poll get_job.
        Produces band CSV+PNG and thermal properties CSV.
        """
        return await asyncio.to_thread(
            run_tool,
            "submit_phonopy_bands_job",
            submit_phonopy_bands_job,
            input_filepath=input_filepath,
            calculator_name=calculator_name,
            supercell=supercell,
            displacement=displacement,
            npoints=npoints,
            input_format=input_format,
        )

    @mcp.tool(output_schema=None)
    async def submit_phonopy_job(
        input_filepath: str,
        calculator_name: str = "emt",
        supercell: Optional[List[int]] = None,
        displacement: float = 0.01,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Submit a phonopy phonon DOS job. Poll get_job. Disabled on Render."""
        return await asyncio.to_thread(
            run_tool,
            "submit_phonopy_job",
            submit_phonopy_job,
            input_filepath=input_filepath,
            calculator_name=calculator_name,
            supercell=supercell,
            displacement=displacement,
            input_format=input_format,
        )

    @mcp.tool(output_schema=None)
    async def submit_phonon_job(
        input_filepath: str,
        calculator_name: str = "emt",
        supercell: Optional[List[int]] = None,
        delta: float = 0.01,
        kpts: Optional[List[int]] = None,
        npts: int = 50,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Submit an ASE finite-displacement phonon DOS job. Poll get_job."""
        return await asyncio.to_thread(
            run_tool,
            "submit_phonon_job",
            submit_phonon_job,
            input_filepath=input_filepath,
            calculator_name=calculator_name,
            supercell=supercell,
            delta=delta,
            kpts=kpts,
            npts=npts,
            input_format=input_format,
        )

    @mcp.tool(output_schema=None)
    async def submit_phonon_bands_job(
        input_filepath: str,
        calculator_name: str = "emt",
        supercell: Optional[List[int]] = None,
        delta: float = 0.01,
        npoints: int = 20,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Submit an ASE finite-displacement phonon band structure job. Poll get_job."""
        return await asyncio.to_thread(
            run_tool,
            "submit_phonon_bands_job",
            submit_phonon_bands_job,
            input_filepath=input_filepath,
            calculator_name=calculator_name,
            supercell=supercell,
            delta=delta,
            npoints=npoints,
            input_format=input_format,
        )

    @mcp.tool()
    async def list_compute_backends() -> Dict:
        """List available compute backends and which one auto would select."""
        from mcp_atomictoolkit.compute import get_backend
        from mcp_atomictoolkit.compute.modal import modal_available

        auto = get_backend("auto")
        return {
            "available": ["local", "modal", "lattice"],
            "auto_selected": auto.name,
            "modal_configured": modal_available(),
            "notes": {
                "local": "In-process threads; dies on restart.",
                "modal": "Durable serverless; requires modal package + token + deployed app.",
                "lattice": "Stub – returns NotImplemented until API client is added.",
            },
        }

    @mcp.tool(output_schema=None)
    async def submit_md_job(
        input_filepath: str,
        input_format: Optional[str] = None,
        output_trajectory_filepath: str = "md.extxyz",
        calculator_name: str = "auto",
        integrator: str = "nvt",
        timestep_fs: float = 1.0,
        temperature_K: float = 300.0,
        steps: Optional[int] = None,
        duration_ps: Optional[float] = None,
        trajectory_interval: int = 10,
        pressure_GPa: float = 0.0,
        backend: str = "auto",
    ) -> Dict:
        """Start a background MD job and return job_id. Poll get_job.

        backend: \"local\" | \"modal\" | \"auto\" (default). Modal requires the
        optional modal package + credentials and a deployed app.
        """
        return await asyncio.to_thread(
            run_tool,
            "submit_md_job",
            submit_md_job,
            input_filepath=input_filepath,
            input_format=input_format,
            output_trajectory_filepath=output_trajectory_filepath,
            calculator_name=calculator_name,
            integrator=integrator,
            timestep_fs=timestep_fs,
            temperature_K=temperature_K,
            steps=steps,
            duration_ps=duration_ps,
            trajectory_interval=trajectory_interval,
            pressure_GPa=pressure_GPa,
            backend=backend,
        )

    @mcp.tool(output_schema=None)
    async def get_job(job_id: str) -> Dict:
        """Get the status and result of a background job."""
        return await asyncio.to_thread(run_tool, "get_job", get_job, job_id=job_id)

    @mcp.tool(output_schema=None)
    async def list_jobs(limit: int = 20) -> Dict:
        """List recent background jobs."""
        return await asyncio.to_thread(run_tool, "list_jobs", list_jobs, limit=limit)

    @mcp.tool(output_schema=None)
    async def cancel_job(job_id: str) -> Dict:
        """Request cancellation of a background job."""
        return await asyncio.to_thread(run_tool, "cancel_job", cancel_job, job_id=job_id)

    @mcp.tool()
    async def surface_energy_workflow(
        input_filepath: str,
        miller: List[int],
        calculator_name: str = DEFAULT_CALCULATOR_NAME,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Compute surface energy for a given Miller index."""
        return run_tool(
            "surface_energy_workflow",
            surface_energy_workflow,
            input_filepath=input_filepath,
            miller=miller,
            calculator_name=calculator_name,
            input_format=input_format,
        )

    @mcp.tool(output_schema=None)
    async def submit_neb_job(
        initial_filepath: str,
        final_filepath: str,
        calculator_name: str = "emt",
        n_images: int = 5,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Submit a NEB job. Poll get_job."""
        return await asyncio.to_thread(
            run_tool,
            "submit_neb_job",
            submit_neb_job,
            initial_filepath=initial_filepath,
            final_filepath=final_filepath,
            calculator_name=calculator_name,
            n_images=n_images,
            input_format=input_format,
        )

    @mcp.tool()
    async def equation_of_state_workflow(
        input_filepath: str,
        calculator_name: str = DEFAULT_CALCULATOR_NAME,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Fit an equation of state and return bulk modulus and equilibrium volume."""
        return run_tool(
            "equation_of_state_workflow",
            equation_of_state_workflow,
            input_filepath=input_filepath,
            calculator_name=calculator_name,
            input_format=input_format,
        )

    @mcp.tool()
    async def vacancy_formation_workflow(
        input_filepath: str,
        calculator_name: str = DEFAULT_CALCULATOR_NAME,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Compute vacancy formation energy."""
        return run_tool(
            "vacancy_formation_workflow",
            vacancy_formation_workflow,
            input_filepath=input_filepath,
            calculator_name=calculator_name,
            input_format=input_format,
        )

    @mcp.tool()
    async def add_adsorbate_workflow(
        input_filepath: str,
        adsorbate: str,
        height: float = 2.0,
        calculator_name: str = DEFAULT_CALCULATOR_NAME,
        input_format: Optional[str] = None,
        output_filepath: str = "adsorbate.extxyz",
    ) -> Dict:
        """Add an adsorbate to a surface and optionally relax."""
        return run_tool(
            "add_adsorbate_workflow",
            add_adsorbate_workflow,
            input_filepath=input_filepath,
            adsorbate=adsorbate,
            height=height,
            calculator_name=calculator_name,
            input_format=input_format,
            output_filepath=output_filepath,
        )

    @mcp.tool()
    async def convert_structure_workflow(
        input_filepath: str,
        output_filepath: str,
        input_format: Optional[str] = None,
        output_format: Optional[str] = None,
    ) -> Dict:
        """Convert a structure file between formats."""
        return run_tool(
            "convert_structure_workflow",
            convert_structure_workflow,
            input_filepath=input_filepath,
            output_filepath=output_filepath,
            input_format=input_format,
            output_format=output_format,
        )

    @mcp.tool()
    async def standardize_cell_workflow(
        input_filepath: str,
        output_filepath: str,
        input_format: Optional[str] = None,
        output_format: Optional[str] = None,
    ) -> Dict:
        """Standardize the cell of a structure."""
        return run_tool(
            "standardize_cell_workflow",
            standardize_cell_workflow,
            input_filepath=input_filepath,
            output_filepath=output_filepath,
            input_format=input_format,
            output_format=output_format,
        )

    @mcp.tool()
    async def fit_lj_and_save(
        input_paths: List[str],
        reference_energies: List[float],
        output_filepath: str = "lj_fit.json",
    ) -> Dict:
        """Fit Lennard-Jones parameters and save."""
        return run_tool(
            "fit_lj_and_save",
            fit_lj_and_save,
            input_paths=input_paths,
            reference_energies=reference_energies,
            output_filepath=output_filepath,
        )

    @mcp.tool()
    async def fit_morse_and_save(
        input_paths: List[str],
        reference_energies: List[float],
        output_filepath: str = "morse_fit.json",
    ) -> Dict:
        """Fit Morse parameters and save."""
        return run_tool(
            "fit_morse_and_save",
            fit_morse_and_save,
            input_paths=input_paths,
            reference_energies=reference_energies,
            output_filepath=output_filepath,
        )

    @mcp.tool()
    async def fit_buckingham_and_save(
        input_paths: List[str],
        reference_energies: List[float],
        output_filepath: str = "buckingham_fit.json",
    ) -> Dict:
        """Fit Buckingham parameters and save."""
        return run_tool(
            "fit_buckingham_and_save",
            fit_buckingham_and_save,
            input_paths=input_paths,
            reference_energies=reference_energies,
            output_filepath=output_filepath,
        )

    @mcp.tool()
    async def trajectory_thermodynamics(
        trajectory_path: str,
    ) -> Dict:
        """Compute thermodynamic properties from a trajectory."""
        return run_tool(
            "trajectory_thermodynamics",
            trajectory_thermodynamics,
            trajectory_path=trajectory_path,
        )

    @mcp.tool()
    async def structure_rmsd(
        structure_a_path: str,
        structure_b_path: str,
    ) -> Dict:
        """Compute RMSD between two structures."""
        return run_tool(
            "structure_rmsd",
            structure_rmsd,
            structure_a_path=structure_a_path,
            structure_b_path=structure_b_path,
        )

    @mcp.tool()
    async def lite_intermediate_scattering(
        trajectory_path: str,
    ) -> Dict:
        """Compute intermediate scattering function (lite version)."""
        return run_tool(
            "lite_intermediate_scattering",
            lite_intermediate_scattering,
            trajectory_path=trajectory_path,
        )

    @mcp.tool()
    async def export_lammps_data(
        input_filepath: str,
        output_filepath: str = "structure.data",
        input_format: Optional[str] = None,
    ) -> Dict:
        """Export structure to LAMMPS data format."""
        return run_tool(
            "export_lammps_data",
            export_lammps_data,
            input_filepath=input_filepath,
            output_filepath=output_filepath,
            input_format=input_format,
        )

    @mcp.tool()
    async def batch_single_point(
        input_paths: List[str],
        calculator_name: str = DEFAULT_CALCULATOR_NAME,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Run single-point calculations on a batch of structures."""
        return run_tool(
            "batch_single_point",
            batch_single_point,
            input_paths=input_paths,
            calculator_name=calculator_name,
            input_format=input_format,
        )

    @mcp.tool()
    async def coordination_analysis(
        input_filepath: str,
        cutoff: float = 3.0,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Analyze coordination numbers."""
        return run_tool(
            "coordination_analysis",
            coordination_analysis,
            input_filepath=input_filepath,
            cutoff=cutoff,
            input_format=input_format,
        )

    @mcp.tool()
    async def apply_fixed_atoms(
        input_filepath: str,
        fixed_indices: List[int],
        output_filepath: str = "fixed.extxyz",
        input_format: Optional[str] = None,
    ) -> Dict:
        """Apply fixed-atom constraints."""
        return run_tool(
            "apply_fixed_atoms",
            apply_fixed_atoms,
            input_filepath=input_filepath,
            fixed_indices=fixed_indices,
            output_filepath=output_filepath,
            input_format=input_format,
        )

    @mcp.tool()
    async def substitute_atom(
        input_filepath: str,
        index: int,
        new_symbol: str,
        output_filepath: str = "substituted.extxyz",
        input_format: Optional[str] = None,
    ) -> Dict:
        """Substitute an atom."""
        return run_tool(
            "substitute_atom",
            substitute_atom,
            input_filepath=input_filepath,
            index=index,
            new_symbol=new_symbol,
            output_filepath=output_filepath,
            input_format=input_format,
        )

    @mcp.tool()
    async def batch_optimize(
        input_paths: List[str],
        calculator_name: str = DEFAULT_CALCULATOR_NAME,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Optimize a batch of structures."""
        return run_tool(
            "batch_optimize",
            batch_optimize,
            input_paths=input_paths,
            calculator_name=calculator_name,
            input_format=input_format,
        )

    @mcp.tool()
    async def list_catalog_entries() -> Dict:
        """List saved catalog entries."""
        return run_tool("list_catalog_entries", list_catalog_entries)

    @mcp.tool()
    async def register_catalog_entry(
        name: str,
        kind: str,
        data: Dict,
    ) -> Dict:
        """Register a catalog entry."""
        return run_tool(
            "register_catalog_entry",
            register_catalog_entry,
            name=name,
            kind=kind,
            data=data,
        )

    @mcp.tool()
    async def remove_catalog_entry(name: str) -> Dict:
        """Remove a catalog entry."""
        return run_tool("remove_catalog_entry", remove_catalog_entry, name=name)

    @mcp.tool()
    async def compute_elastic_tensor(
        input_filepath: str,
        calculator_name: str = DEFAULT_CALCULATOR_NAME,
        input_format: Optional[str] = None,
    ) -> Dict:
        """Compute elastic tensor."""
        return run_tool(
            "compute_elastic_tensor",
            compute_elastic_tensor,
            input_filepath=input_filepath,
            calculator_name=calculator_name,
            input_format=input_format,
        )

    @mcp.tool()
    async def register_calculator_from_file(
        filepath: str,
        name: str,
    ) -> Dict:
        """Register a calculator from a file."""
        return run_tool(
            "register_calculator_from_file",
            register_calculator_from_file,
            filepath=filepath,
            name=name,
        )

    @mcp.tool()
    async def list_registered_calculators() -> Dict:
        """List registered calculators."""
        return run_tool("list_registered", list_registered)

    @mcp.tool()
    async def generate_lattice_scan_dataset(
        formula: str = "Cu",
        crystal_system: str = "fcc",
        lattice_min: float = 3.5,
        lattice_max: float = 4.5,
        n_points: int = 5,
        calculator_name: str = "auto",
        output_dir: str = "datasets/lattice_scan",
        name: str = "lattice_scan",
    ) -> Dict:
        """Generate a labeled lattice-scan dataset (structures + energies + provenance manifest).

        Useful for analytical fitting or simple ML models. Works with EMT on free hosts.
        Returns manifest path, structure list, and provenance.
        """
        from mcp_atomictoolkit.workflows.dataset_gen import generate_lattice_scan_dataset as _gen
        return await asyncio.to_thread(
            run_tool,
            "generate_lattice_scan_dataset",
            _gen,
            formula=formula,
            crystal_system=crystal_system,
            lattice_min=lattice_min,
            lattice_max=lattice_max,
            n_points=n_points,
            calculator_name=calculator_name,
            output_dir=output_dir,
            name=name,
        )

    @mcp.tool()
    async def assess_dataset(manifest_path: str) -> Dict:
        """Return basic energy statistics for a dataset manifest JSON."""
        from mcp_atomictoolkit.workflows.dataset_gen import assess_dataset as _assess
        return await asyncio.to_thread(
            run_tool,
            "assess_dataset",
            _assess,
            manifest_path=manifest_path,
        )

    @mcp.tool()
    async def fit_simple_ridge(
        input_paths: List[str],
        reference_energies: List[float],
        name: str = "fitted_ridge",
        ridge_lambda: float = 1e-3,
        output_filepath: str = "ridge_fit.json",
    ) -> Dict:
        """Fit a lightweight ridge model (energy vs volume) and register it.

        Suitable for small datasets from generate_lattice_scan_dataset.
        Returns RMSE, weights, and a provenance JSON artifact.
        """
        from mcp_atomictoolkit.workflows.fit_simple_ridge import fit_simple_ridge as _fit
        return await asyncio.to_thread(
            run_tool,
            "fit_simple_ridge",
            _fit,
            input_paths=input_paths,
            reference_energies=reference_energies,
            name=name,
            ridge_lambda=ridge_lambda,
            output_filepath=output_filepath,
        )


    @mcp.tool()
    async def store_artifact(local_path: str, backend: str = "auto") -> Dict:
        """Copy a local file into durable object storage and return its key.

        Survives process restarts. Use the returned key with get_stored_artifact
        or the existing artifact download flow.
        """
        from mcp_atomictoolkit.storage import store_file
        return await asyncio.to_thread(store_file, local_path, backend)

    @mcp.tool()
    async def get_stored_artifact(key: str, dest_path: Optional[str] = None, backend: str = "auto") -> Dict:
        """Retrieve a previously stored artifact by key."""
        from mcp_atomictoolkit.storage import get_object_store
        store = get_object_store(backend)
        return await asyncio.to_thread(store.get, key, dest_path)

    @mcp.tool()
    async def list_stored_artifacts(prefix: str = "", backend: str = "auto") -> Dict:
        """List objects in durable storage."""
        from mcp_atomictoolkit.storage import get_object_store
        items = await asyncio.to_thread(get_object_store(backend).list, prefix)
        return {"count": len(items), "items": items, "backend": get_object_store(backend).name}

    @mcp.tool()
    async def run_end_to_end_recipe(
        formula: str = "Cu",
        crystal_system: str = "fcc",
        n_points: int = 5,
        calculator_name: str = "auto",
        md_steps: int = 20,
    ) -> Dict:
        """One-call loop: generate lattice-scan dataset, fit ridge, validate, short MD.

        Useful when intermediate files may not survive across separate tool calls.
        Returns dataset manifest, fit RMSE, validation single-point, and MD result.
        """
        from mcp_atomictoolkit.workflows.run_recipe import run_end_to_end_recipe as _run
        return await asyncio.to_thread(
            run_tool,
            "run_end_to_end_recipe",
            _run,
            formula=formula,
            crystal_system=crystal_system,
            n_points=n_points,
            calculator_name=calculator_name,
            md_steps=md_steps,
        )

    @mcp.tool()
    async def generate_strained_dataset(
        formula: str = "Cu",
        crystal_system: str = "fcc",
        lattice_constant: float = 3.6,
        strain_min: float = -0.02,
        strain_max: float = 0.02,
        n_points: int = 5,
        calculator_name: str = "auto",
    ) -> Dict:
        """Generate an isotropically strained dataset with energies and provenance."""
        from mcp_atomictoolkit.workflows.dataset_gen import generate_strained_dataset as _gen
        return await asyncio.to_thread(
            run_tool, "generate_strained_dataset", _gen,
            formula=formula, crystal_system=crystal_system, lattice_constant=lattice_constant,
            strain_min=strain_min, strain_max=strain_max, n_points=n_points, calculator_name=calculator_name,
        )

    @mcp.tool()
    async def generate_vacancy_dataset(
        formula: str = "Cu",
        crystal_system: str = "fcc",
        lattice_constant: float = 3.6,
        supercell: int = 2,
        calculator_name: str = "auto",
    ) -> Dict:
        """Generate perfect + vacancy structures with energies and provenance."""
        from mcp_atomictoolkit.workflows.dataset_gen import generate_vacancy_dataset as _gen
        return await asyncio.to_thread(
            run_tool, "generate_vacancy_dataset", _gen,
            formula=formula, crystal_system=crystal_system, lattice_constant=lattice_constant,
            supercell=supercell, calculator_name=calculator_name,
        )

    @mcp.tool()
    async def curate_dataset(
        manifest_path: str,
        energy_min: Optional[float] = None,
        energy_max: Optional[float] = None,
        output_path: str = "datasets/curated/manifest.json",
    ) -> Dict:
        """Filter a dataset manifest by energy window and write a new version."""
        from mcp_atomictoolkit.workflows.dataset_gen import curate_dataset as _cur
        return await asyncio.to_thread(
            run_tool, "curate_dataset", _cur,
            manifest_path=manifest_path, energy_min=energy_min, energy_max=energy_max, output_path=output_path,
        )

    @mcp.tool()
    async def describe_job_limits() -> Dict:
        """Report free-tier clamps, Modal readiness, and recommended backend.

        Agents should call this before long MD/NEB/phonon jobs.
        """
        import os
        from mcp_atomictoolkit.compute import get_backend
        from mcp_atomictoolkit.compute.modal import modal_available
        auto = get_backend("auto")
        free_tier = os.environ.get("ATOMIC_FREE_TIER", "0") == "1" or os.environ.get("RENDER") == "true"
        max_md_steps = int(os.environ.get("ATOMIC_MAX_MD_STEPS", "40" if free_tier else "10000"))
        return {
            "status": "ok",
            "free_tier": free_tier,
            "max_md_steps": max_md_steps,
            "modal_available": modal_available(),
            "auto_backend": auto.name,
            "hints": [
                "Prefer submit_md_job + get_job for runs longer than a few seconds.",
                "On free tier, MD steps are clamped; increase via ATOMIC_MAX_MD_STEPS or use backend='modal'.",
                "Enable Modal with: pip install modal && modal token set && modal deploy src/mcp_atomictoolkit/compute/modal_app.py",
                "Store large outputs with store_artifact so they survive restarts.",
            ],
        }


    @mcp.tool()
    async def generate_dataset_from_trajectory(
        trajectory_path: str,
        stride: int = 10,
        max_frames: int = 20,
        calculator_name: str = "auto",
        relabel: bool = True,
        output_dir: str = "datasets/from_traj",
        name: str = "from_traj",
    ) -> Dict:
        """Sample frames from an MD trajectory, optionally re-label, and write a dataset manifest."""
        from mcp_atomictoolkit.workflows.dataset_gen import generate_dataset_from_trajectory as _gen
        return await asyncio.to_thread(
            run_tool, "generate_dataset_from_trajectory", _gen,
            trajectory_path=trajectory_path, stride=stride, max_frames=max_frames,
            calculator_name=calculator_name, relabel=relabel, output_dir=output_dir, name=name,
        )

    _REGISTERED = True

    @mcp.tool()
    async def describe_calculator_status_workflow() -> Dict:
        """Report which calculators are importable on this host (emt, lj, morse, kim, orb, nequix, xnn)."""
        from mcp_atomictoolkit.calculators import describe_calculator_status
        return describe_calculator_status()
