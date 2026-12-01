"""Molecular dynamics runner utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

from ase import Atoms, units
from ase.io import Trajectory, write
from ase.md.langevin import Langevin
from ase.md.nptberendsen import NPTBerendsen
from ase.md.nvtberendsen import NVTBerendsen
from ase.md.velocitydistribution import thermalize_momenta
from ase.md.verlet import VelocityVerlet
from ase.md.logger import MDLogger

from mcp_atomictoolkit.io_handlers import read_structure
from mcp_atomictoolkit.calculators import DEFAULT_CALCULATOR_NAME, resolve_calculator


@dataclass
class MDSummary:
    """Summary statistics for an MD run."""

    steps: int
    timestep_fs: float
    integrator: str
    target_temperature_K: float
    mean_temperature_K: float
    final_temperature_K: float
    initial_potential_energy: float
    final_potential_energy: float
    initial_kinetic_energy: float
    final_kinetic_energy: float
    initial_total_energy: float
    final_total_energy: float

    def as_dict(self) -> Dict[str, float]:
        """Convert summary to a dictionary."""
        return {
            "steps": self.steps,
            "timestep_fs": self.timestep_fs,
            "integrator": self.integrator,
            "target_temperature_K": self.target_temperature_K,
            "mean_temperature_K": self.mean_temperature_K,
            "final_temperature_K": self.final_temperature_K,
            "initial_potential_energy": self.initial_potential_energy,
            "final_potential_energy": self.final_potential_energy,
            "initial_kinetic_energy": self.initial_kinetic_energy,
            "final_kinetic_energy": self.final_kinetic_energy,
            "initial_total_energy": self.initial_total_energy,
            "final_total_energy": self.final_total_energy,
        }


def _attach_trajectory_writer(
    md,
    atoms: Atoms,
    trajectory_path: Path,
    fmt: str,
    interval: int,
) -> None:
    """Attach a trajectory writer to the MD run."""
    if fmt == "traj":
        traj = Trajectory(str(trajectory_path), "w", atoms)
        md.attach(traj.write, interval=interval)
        return

    if trajectory_path.exists():
        trajectory_path.unlink()

    def _write_extxyz():
        # First frame creates the file; subsequent frames append.
        append = trajectory_path.exists()
        write(str(trajectory_path), atoms, format=fmt, append=append)

    md.attach(_write_extxyz, interval=interval)


def _initialize_velocities(atoms: Atoms, temperature_K: float) -> None:
    """Initialize velocities using the modern thermalize_momenta API.

    Removes center-of-mass motion and angular momentum by default.
    Avoids the legacy MaxwellBoltzmannDistribution + Stationary path that
    raises on 0 K rescale in recent ASE.
    """
    thermalize_momenta(atoms, temperature_K=temperature_K)


def _select_integrator(
    atoms: Atoms,
    integrator: str,
    timestep_fs: float,
    temperature_K: float,
    friction: float,
    taut: float,
    pressure_GPa: float = 0.0,
    taup: float = 1000.0,
    compressibility_au: Optional[float] = None,
):
    """Return an ASE MD integrator."""
    integrator_lower = integrator.lower()
    dt = timestep_fs * units.fs
    if integrator_lower in {"velocityverlet", "nve"}:
        return VelocityVerlet(atoms, dt)
    if integrator_lower in {"langevin", "nvt-langevin"}:
        return Langevin(atoms, dt, temperature_K=temperature_K, friction=friction)
    if integrator_lower in {"nvt", "nvt-berendsen"}:
        return NVTBerendsen(atoms, dt, temperature_K=temperature_K, taut=taut)
    if integrator_lower in {"npt", "npt-berendsen"}:
        npt_kwargs = {
            "temperature_K": temperature_K,
            "taut": taut,
            "pressure_au": pressure_GPa * units.GPa,
            "taup": taup,
        }
        if compressibility_au is not None:
            npt_kwargs["compressibility_au"] = compressibility_au
        else:
            npt_kwargs["compressibility_au"] = 4.57e-5 / units.bar
        return NPTBerendsen(atoms, dt, **npt_kwargs)

    raise ValueError(
        "Unknown integrator. Use 'velocityverlet', 'langevin', 'nvt', or 'npt'."
    )


def run_md(
    input_filepath: str,
    input_format: Optional[str] = None,
    output_trajectory_filepath: str = "md.extxyz",
    output_format: Optional[str] = None,
    log_filepath: str = "md.log",
    summary_filepath: str = "md_summary.txt",
    calculator_name: str = DEFAULT_CALCULATOR_NAME,
    integrator: str = "velocityverlet",
    timestep_fs: float = 1.0,
    temperature_K: float = 300.0,
    steps: int = 100,
    friction: float = 0.02,
    taut: float = 100.0,
    trajectory_interval: int = 1,
    pressure_GPa: float = 0.0,
    taup: float = 1000.0,
    compressibility_au: Optional[float] = None,
    progress_callback=None,
    should_stop=None,
    chunk_steps: int = 20,
) -> Dict:
    """Run an ASE molecular dynamics simulation.

    Args:
        input_filepath: Path to input structure file.
        input_format: Structure file format (optional).
        output_trajectory_filepath: Path to output trajectory file (.traj/.extxyz).
        output_format: Trajectory format (optional, inferred from path).
        log_filepath: Path to log file for MD energies/temperature.
        summary_filepath: Path to summary file for MD statistics.
        calculator_name: Type of MLIP ('auto', 'kim', 'nequix', 'orb', or 'emt').
        integrator: Integrator ('velocityverlet', 'langevin', 'nvt', 'npt').
        timestep_fs: MD timestep in femtoseconds.
        temperature_K: Target temperature in Kelvin.
        steps: Number of MD steps.
        friction: Langevin friction coefficient (1/fs).
        taut: NVT/NPT Berendsen thermostat time constant (ASE time units).
        trajectory_interval: Interval between trajectory writes.
        pressure_GPa: External pressure for NPT Berendsen (GPa).
        taup: NPT Berendsen barostat time constant (ASE time units).
        compressibility_au: Optional NPT compressibility in ASE units.

    Returns:
        Dict containing output file paths and summary statistics.
    """
    atoms = read_structure(input_filepath, input_format)
    species = sorted(set(atoms.get_chemical_symbols()))
    calculator, calculator_used, calculator_errors = resolve_calculator(
        calculator_name,
        species=species,
    )
    atoms.calc = calculator

    _initialize_velocities(atoms, temperature_K)

    md = _select_integrator(
        atoms=atoms,
        integrator=integrator,
        timestep_fs=timestep_fs,
        temperature_K=temperature_K,
        friction=friction,
        taut=taut,
        pressure_GPa=pressure_GPa,
        taup=taup,
        compressibility_au=compressibility_au,
    )

    trajectory_path = Path(output_trajectory_filepath)
    trajectory_path.parent.mkdir(parents=True, exist_ok=True)
    fmt = output_format or trajectory_path.suffix.lstrip(".") or "extxyz"
    _attach_trajectory_writer(
        md,
        atoms,
        trajectory_path,
        fmt,
        trajectory_interval,
    )

    log_path = Path(log_filepath)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = MDLogger(
        md,
        atoms,
        str(log_path),
        header=True,
        stress=False,
        peratom=False,
        mode="w",
    )
    md.attach(logger, interval=1)

    initial_potential = atoms.get_potential_energy()
    initial_kinetic = atoms.get_kinetic_energy()
    initial_total = initial_potential + initial_kinetic

    temperatures = []

    def _record_temperature():
        temperatures.append(atoms.get_temperature())

    md.attach(_record_temperature, interval=1)
    completed = 0
    chunk = max(1, int(chunk_steps))
    while completed < steps:
        if should_stop is not None and should_stop():
            break
        n = min(chunk, steps - completed)
        md.run(n)
        completed += n
        if progress_callback is not None:
            progress_callback(completed, steps)
    steps = completed

    final_potential = atoms.get_potential_energy()
    final_kinetic = atoms.get_kinetic_energy()
    final_total = final_potential + final_kinetic
    final_temperature = atoms.get_temperature()
    mean_temperature = (
        sum(temperatures) / len(temperatures) if temperatures else final_temperature
    )

    summary = MDSummary(
        steps=steps,
        timestep_fs=timestep_fs,
        integrator=integrator,
        target_temperature_K=temperature_K,
        mean_temperature_K=mean_temperature,
        final_temperature_K=final_temperature,
        initial_potential_energy=initial_potential,
        final_potential_energy=final_potential,
        initial_kinetic_energy=initial_kinetic,
        final_kinetic_energy=final_kinetic,
        initial_total_energy=initial_total,
        final_total_energy=final_total,
    )

    summary_path = Path(summary_filepath)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_text = "\n".join(
        f"{key}: {value}" for key, value in summary.as_dict().items()
    )
    summary_path.write_text(summary_text)

    return {
        "trajectory_filepath": str(trajectory_path.absolute()),
        "log_filepath": str(log_path.absolute()),
        "summary_filepath": str(summary_path.absolute()),
        "summary": summary.as_dict(),
        "calculator_requested": calculator_name,
        "calculator_used": calculator_used,
        "calculator_fallbacks": calculator_errors,
    }
