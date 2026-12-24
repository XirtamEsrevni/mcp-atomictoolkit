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
                    "analyze_trajectory_workflow / autocorrelation_workflow"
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
