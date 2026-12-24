"""Lean command-line interface wrapping the high-level workflows.

Usage:
  atomictoolkit capabilities
  atomictoolkit build Cu --structure-type bulk --crystal-system fcc --output structure.extxyz
  atomictoolkit optimize structure.extxyz --calculator auto
  atomictoolkit md structure.extxyz --steps 50 --temperature 300

JSON output by default. Results match the corresponding MCP tools.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from mcp_atomictoolkit.workflows.core import (
    analyze_structure_workflow,
    analyze_trajectory_workflow,
    autocorrelation_workflow,
    build_structure_workflow,
    estimate_elastic_workflow,
    list_workspace_capabilities_workflow,
    optimize_structure_workflow,
    relax_and_md_workflow,
    run_md_workflow,
    single_point_workflow,
)


def _print_result(result: dict[str, Any], fmt: str = "json") -> None:
    if fmt == "json":
        print(json.dumps(result, indent=2, default=str))
    else:
        print(result)


def cmd_capabilities(args: argparse.Namespace) -> None:
    result = list_workspace_capabilities_workflow()
    _print_result(result, args.format)


def cmd_build(args: argparse.Namespace) -> None:
    result = build_structure_workflow(
        formula=args.formula,
        structure_type=args.structure_type,
        crystal_system=args.crystal_system,
        lattice_constant=args.lattice_constant,
        output_filepath=args.output,
    )
    _print_result(result, args.format)


def cmd_optimize(args: argparse.Namespace) -> None:
    result = optimize_structure_workflow(
        input_filepath=args.input,
        calculator_name=args.calculator,
        max_steps=args.max_steps,
        fmax=args.fmax,
        output_filepath=args.output,
    )
    _print_result(result, args.format)


def cmd_single_point(args: argparse.Namespace) -> None:
    result = single_point_workflow(
        input_filepath=args.input,
        calculator_name=args.calculator,
    )
    _print_result(result, args.format)


def cmd_elastic(args: argparse.Namespace) -> None:
    result = estimate_elastic_workflow(
        input_filepath=args.input,
        calculator_name=args.calculator,
        strain_max=args.strain_max,
    )
    _print_result(result, args.format)


def cmd_md(args: argparse.Namespace) -> None:
    result = run_md_workflow(
        input_filepath=args.input,
        calculator_name=args.calculator,
        integrator=args.integrator,
        timestep_fs=args.timestep,
        temperature_K=args.temperature,
        steps=args.steps,
        output_trajectory_filepath=args.output,
    )
    _print_result(result, args.format)


def cmd_relax_md(args: argparse.Namespace) -> None:
    result = relax_and_md_workflow(
        input_filepath=args.input,
        calculator_name=args.calculator,
        max_steps=args.max_steps,
        fmax=args.fmax,
        integrator=args.integrator,
        temperature_K=args.temperature,
        steps=args.steps,
    )
    _print_result(result, args.format)


def cmd_analyze_structure(args: argparse.Namespace) -> None:
    result = analyze_structure_workflow(
        filepath=args.input,
        output_dir=args.output_dir,
    )
    _print_result(result, args.format)


def cmd_analyze_trajectory(args: argparse.Namespace) -> None:
    result = analyze_trajectory_workflow(
        filepath=args.input,
        output_dir=args.output_dir,
        timestep_fs=args.timestep,
    )
    _print_result(result, args.format)


def cmd_autocorrelation(args: argparse.Namespace) -> None:
    result = autocorrelation_workflow(
        filepath=args.input,
        output_dir=args.output_dir,
        timestep_fs=args.timestep,
    )
    _print_result(result, args.format)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="atomictoolkit",
        description="Lean CLI for Atomic Toolkit workflows (same results as MCP tools).",
    )
    parser.add_argument("--format", choices=["json", "raw"], default="json", help="Output format")
    sub = parser.add_subparsers(dest="command", required=True)

    # capabilities
    p = sub.add_parser("capabilities", help="List calculators, integrators, and structure operations")
    p.set_defaults(func=cmd_capabilities)

    # build
    p = sub.add_parser("build", help="Build a structure from formula")
    p.add_argument("formula", help="Chemical formula, e.g. Cu or H2O")
    p.add_argument("--structure-type", default="bulk")
    p.add_argument("--crystal-system", default="fcc")
    p.add_argument("--lattice-constant", type=float, default=4.0)
    p.add_argument("--output", default="structure.extxyz")
    p.set_defaults(func=cmd_build)

    # optimize
    p = sub.add_parser("optimize", help="Geometry optimization")
    p.add_argument("input", help="Input structure file")
    p.add_argument("--calculator", default="auto")
    p.add_argument("--max-steps", type=int, default=50)
    p.add_argument("--fmax", type=float, default=0.1)
    p.add_argument("--output", default="optimized.extxyz")
    p.set_defaults(func=cmd_optimize)

    # single-point
    p = sub.add_parser("single-point", help="Single-point energy/forces")
    p.add_argument("input")
    p.add_argument("--calculator", default="auto")
    p.set_defaults(func=cmd_single_point)

    # elastic
    p = sub.add_parser("elastic", help="Isotropic bulk modulus estimate")
    p.add_argument("input")
    p.add_argument("--calculator", default="auto")
    p.add_argument("--strain-max", type=float, default=0.02)
    p.set_defaults(func=cmd_elastic)

    # md
    p = sub.add_parser("md", help="Run molecular dynamics")
    p.add_argument("input")
    p.add_argument("--calculator", default="auto")
    p.add_argument("--integrator", default="nvt")
    p.add_argument("--timestep", type=float, default=1.0)
    p.add_argument("--temperature", type=float, default=300.0)
    p.add_argument("--steps", type=int, default=100)
    p.add_argument("--output", default="md.extxyz")
    p.set_defaults(func=cmd_md)

    # relax-md
    p = sub.add_parser("relax-md", help="Relax then run MD")
    p.add_argument("input")
    p.add_argument("--calculator", default="auto")
    p.add_argument("--max-steps", type=int, default=50)
    p.add_argument("--fmax", type=float, default=0.1)
    p.add_argument("--integrator", default="npt")
    p.add_argument("--temperature", type=float, default=300.0)
    p.add_argument("--steps", type=int, default=100)
    p.set_defaults(func=cmd_relax_md)

    # analyze-structure
    p = sub.add_parser("analyze-structure", help="Analyze a structure")
    p.add_argument("input")
    p.add_argument("--output-dir", default="analysis_outputs/structure")
    p.set_defaults(func=cmd_analyze_structure)

    # analyze-trajectory
    p = sub.add_parser("analyze-trajectory", help="Analyze a trajectory")
    p.add_argument("input")
    p.add_argument("--output-dir", default="analysis_outputs/trajectory")
    p.add_argument("--timestep", type=float, default=1.0)
    p.set_defaults(func=cmd_analyze_trajectory)

    # autocorrelation
    p = sub.add_parser("autocorrelation", help="VACF / diffusion analysis")
    p.add_argument("input")
    p.add_argument("--output-dir", default="analysis_outputs/autocorrelation")
    p.add_argument("--timestep", type=float, default=1.0)
    p.set_defaults(func=cmd_autocorrelation)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
