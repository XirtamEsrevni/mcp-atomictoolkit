"""Calculator configuration helpers for MLIP backends."""

import logging
import os
import warnings
from typing import TYPE_CHECKING, Sequence

from mcp_atomictoolkit.calculator_registry import get_registered

if TYPE_CHECKING:
    from ase.calculators.emt import EMT as EMTCalculator
    from ase.calculators.kim.kim import KIM as KIMCalculator
    from nequix.calculator import NequixCalculator
    from orb_models.forcefield.calculator import ORBCalculator

NEQUIX_DEFAULT_MODEL = "nequix-mp-1"
NEQUIX_DEFAULT_BACKEND = "jax"
KIM_DEFAULT_MODEL = "LJ_ElliottAkerson_2015_Universal__MO_959249795837_003"
# Last-resort ASE EMT metals: Al, Cu, Ag, Au, Ni, Pd, Pt.
EMT_SUPPORTED_ELEMENTS = frozenset({"Al", "Cu", "Ag", "Au", "Ni", "Pd", "Pt"})
# Default to auto-selection so low-resource environments can fall back when
# heavyweight dependencies (e.g., KIM API) are unavailable.
DEFAULT_CALCULATOR_NAME = "auto"
MLIP_CANDIDATES = ("kim", "orb", "nequix")
ANALYTICAL_CANDIDATES = ("emt", "lj", "morse")
AUTO_CANDIDATES = MLIP_CANDIDATES + ("emt",)
HEAVY_CANDIDATES = MLIP_CANDIDATES
INTEGRATORS = (
    "velocityverlet",
    "nve",
    "langevin",
    "nvt-langevin",
    "nvt",
    "nvt-berendsen",
    "npt",
    "npt-berendsen",
)

logger = logging.getLogger("mcp_atomictoolkit.calculators")


def _configure_jax_for_cpu() -> None:
    """Force JAX/Nequix execution on CPU-only runtimes."""
    os.environ["JAX_PLUGINS"] = ""
    os.environ["JAX_SKIP_JAXLIB_PJRT_CUDA_PLUGIN"] = "1"
    os.environ["JAX_SKIP_JAXLIB_PJRT_ROCM_PLUGIN"] = "1"
    os.environ["JAX_PLATFORMS"] = "cpu"
    os.environ["JAX_PLATFORM_NAME"] = "cpu"
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    os.environ["JAX_CUDA_VISIBLE_DEVICES"] = ""


_configure_jax_for_cpu()


def _normalize_calculator_name(calculator_name: str) -> str:
    """Return canonical calculator key, accepting common aliases/typos."""
    normalized = calculator_name.strip().lower()
    aliases = {
        "auto-select": "auto",
        "auto_select": "auto",
        "neqix": "nequix",
        "orb of nequix": "orb",
        "orb-of-nequix": "orb",
        "openkim": "kim",
        "kim-model": "kim",
        "kim_model": "kim",
        "ase-emt": "emt",
        "ase_emt": "emt",
        "effective-medium-theory": "emt",
    }
    return aliases.get(normalized, normalized)


def get_orb_calculator() -> "ORBCalculator":
    """Initialize Orb calculator."""
    from orb_models.forcefield import pretrained
    from orb_models.forcefield.calculator import ORBCalculator

    orbff = pretrained.orb_v2(device="cpu")
    calculator = ORBCalculator(orbff, device="cpu")
    return calculator


def get_nequix_calculator(
    model_name: str = NEQUIX_DEFAULT_MODEL,
    backend: str = NEQUIX_DEFAULT_BACKEND,
) -> "NequixCalculator":
    """Initialize Nequix calculator on CPU."""
    if backend == "jax":
        _configure_jax_for_cpu()

    from nequix.calculator import NequixCalculator

    return NequixCalculator(
        model_name,
        backend=backend,
    )


def _normalize_species(species: Sequence[str] | None) -> list[str]:
    """Return a sorted, unique list of chemical symbols."""
    if not species:
        return []
    unique_species = {symbol for symbol in species if symbol}
    return sorted(unique_species)


def _select_kim_model_id(
    species: Sequence[str] | None,
) -> str:
    """Select the first available KIM model ID for the given species."""
    normalized_species = _normalize_species(species)
    try:
        from kim_query import get_available_models
    except Exception as exc:
        warnings.warn(
            (
                "kim-query is unavailable; falling back to the default KIM model "
                f"'{KIM_DEFAULT_MODEL}'. Original error: {exc}"
            ),
            RuntimeWarning,
        )
        return KIM_DEFAULT_MODEL

    if not normalized_species:
        return KIM_DEFAULT_MODEL

    try:
        models = get_available_models(
            species=normalized_species,
            potential_type=["any"],
        )
    except Exception as exc:
        warnings.warn(
            (
                "Failed to query OpenKIM models; falling back to the default KIM model "
                f"'{KIM_DEFAULT_MODEL}'. Original error: {exc}"
            ),
            RuntimeWarning,
        )
        return KIM_DEFAULT_MODEL

    if not models:
        return KIM_DEFAULT_MODEL

    first = models[0]
    if isinstance(first, str):
        return first
    if isinstance(first, dict):
        for key in ("model", "model_id", "kim_id", "extended_id", "id"):
            value = first.get(key)
            if value:
                return value
        return KIM_DEFAULT_MODEL
    return str(first)


def get_emt_calculator(
    species: Sequence[str] | None = None,
):
    """Initialize ASE Effective Medium Theory calculator for supported metals."""
    from ase.calculators.emt import EMT

    normalized_species = _normalize_species(species)
    unsupported = sorted(set(normalized_species) - EMT_SUPPORTED_ELEMENTS)
    if unsupported:
        raise ValueError(
            "EMT does not support species "
            f"{unsupported}. Supported elements: {sorted(EMT_SUPPORTED_ELEMENTS)}."
        )
    return EMT()


def get_kim_calculator(
    species: Sequence[str] | None = None,
) -> "KIMCalculator":
    """Initialize a KIM calculator for the requested species."""
    model_id = _select_kim_model_id(species)
    try:
        from ase.calculators.kim.kim import KIM
    except Exception as exc:
        message = (
            "Failed to import ASE KIM calculator. Ensure the KIM API and kimpy are "
            "installed. See https://openkim.org/kim-api for installation instructions."
        )
        raise RuntimeError(message) from exc
    try:
        return KIM(model_id)
    except Exception as exc:
        if model_id != KIM_DEFAULT_MODEL:
            warnings.warn(
                (
                    f"KIM model '{model_id}' is unavailable; falling back to "
                    f"default model '{KIM_DEFAULT_MODEL}'. Original error: {exc}"
                ),
                RuntimeWarning,
            )
            try:
                return KIM(KIM_DEFAULT_MODEL)
            except Exception as fallback_exc:
                message = (
                    f"Failed to initialize KIM model '{model_id}' and fallback model "
                    f"'{KIM_DEFAULT_MODEL}'. Ensure the KIM API and kimpy are installed "
                    "and that the models are available locally."
                )
                raise RuntimeError(message) from fallback_exc
        message = (
            f"Failed to initialize KIM model '{model_id}'. Ensure the KIM API and kimpy "
            "are installed and that the model is available locally."
        )
        raise RuntimeError(message) from exc


def _get_calculator_by_key(
    calculator_key: str,
    species: Sequence[str] | None,
) -> "ORBCalculator | NequixCalculator | KIMCalculator | EMTCalculator":
    if calculator_key == "orb":
        return get_orb_calculator()
    if calculator_key == "nequix":
        return get_nequix_calculator()
    if calculator_key == "kim":
        return get_kim_calculator(species=species)
    if calculator_key == "emt":
        return get_emt_calculator(species=species)
    if calculator_key == "lj":
        return get_lj_calculator()
    if calculator_key == "morse":
        return get_morse_calculator()
    if calculator_key == "xnn":
        return get_xnn_calculator()
    raise ValueError(f"Unknown calculator type: {calculator_key}")




def list_xnn_models() -> dict:
    """Return available xnn foundation models when the optional extra is installed.

    Returns a dict with ``available``, ``models`` (list of strings), and an
    optional ``error`` message. Never raises; safe to call from a tool.
    """
    if _host_blocks_heavy_calculators():
        return {"available": False, "models": [], "error": "disabled on Render (PyTorch + model weights)"}
    try:
        from xnn.common.models import list_models
    except ImportError:
        return {
            "available": False,
            "models": [],
            "error": "xnns not installed (pip install 'mcp-atomictoolkit[xnn]')",
        }
    try:
        models = list(list_models())
    except Exception as exc:
        return {"available": False, "models": [], "error": str(exc)}
    return {"available": True, "models": [str(m) for m in models], "error": None}


def get_xnn_calculator(model: str | None = None):
    """ASE calculator from MolSSI xnn (optional [xnn] extra).

    Uses XNNCalculator.from_pretrained. Model defaults to MACE-OFF23-small
    or the XNN_MODEL environment variable. Disabled on Render.
    """
    if _host_blocks_heavy_calculators():
        raise RuntimeError(
            "xnn is not available on the Render image (PyTorch + model weights)."
        )
    try:
        from xnn.common.deploy import XNNCalculator
    except ImportError as exc:
        raise RuntimeError(
            "xnn is not installed. Install the optional extra: pip install 'mcp-atomictoolkit[xnn]'"
        ) from exc
    chosen = model or __import__("os").environ.get("XNN_MODEL", "mace-off23-small")
    return XNNCalculator.from_pretrained(chosen)


def get_lj_calculator():
    """Lennard-Jones. Ships with ASE and fits the Render memory limit."""
    from ase.calculators.lj import LennardJones

    return LennardJones()


def get_morse_calculator():
    """Morse pair potential. Ships with ASE and fits the Render memory limit."""
    from ase.calculators.morse import MorsePotential

    return MorsePotential()


def _render_limited() -> bool:
    return _host_blocks_heavy_calculators()


def _auto_candidates(species: Sequence[str] | None) -> tuple[str, ...]:
    if not _render_limited():
        return AUTO_CANDIDATES
    normalized = set(_normalize_species(species))
    if not normalized or normalized <= EMT_SUPPORTED_ELEMENTS:
        return ("emt",)
    return ("lj",)


def resolve_calculator(
    calculator_name: str,
    species: Sequence[str] | None = None,
) -> tuple["ORBCalculator | NequixCalculator | KIMCalculator | EMTCalculator", str, list[str]]:
    """Resolve a calculator, optionally falling back when auto-selection is used."""
    calculator_key = _normalize_calculator_name(calculator_name)
    from mcp_atomictoolkit.discovery_calculators import maybe_load_discovery

    discovered = maybe_load_discovery(calculator_key)
    if discovered is not None:
        return discovered
    registered = get_registered(calculator_key)
    if registered is not None:
        calculator = registered()
        return calculator, calculator_key, []
    if _render_limited() and calculator_key in HEAVY_CANDIDATES:
        raise ValueError(
            f"Calculator '{calculator_key}' is not available on the 512 MB Render image. "
            "Use emt, lj, or morse. KIM needs the system library; Orb and Nequix need ML stacks."
        )
    if calculator_key == "auto":
        candidates = _auto_candidates(species)
    else:
        candidates = (calculator_key,)

    errors: list[str] = []
    attempted: list[str] = []
    for candidate in candidates:
        attempted.append(candidate)
        try:
            calculator = _get_calculator_by_key(candidate, species)
        except Exception as exc:
            errors.append(f"{candidate}: {exc}")
            logger.warning(
                "Calculator '%s' unavailable: %s",
                candidate,
                exc,
                exc_info=True,
            )
            continue
        return calculator, candidate, errors

    attempted_summary = ", ".join(attempted)
    detail = "; ".join(errors) or "no additional error details"
    raise RuntimeError(
        f"Failed to initialize any MLIP calculator (attempted: {attempted_summary}). Details: {detail}"
    )


def get_calculator(
    calculator_name: str,
    species: Sequence[str] | None = None,
) -> "ORBCalculator | NequixCalculator | KIMCalculator | EMTCalculator":
    """Return an ASE calculator for the requested MLIP."""
    calculator, _used, _errors = resolve_calculator(
        calculator_name,
        species=species,
    )
    return calculator


def _host_blocks_heavy_calculators() -> bool:
    explicit = os.environ.get("MEMORY_PROFILE", "").strip().lower()
    if explicit in {"full", "off", "disabled"}:
        return False
    if explicit in {"render", "lite", "free", "low"}:
        return True
    return os.environ.get("RENDER", "").strip().lower() in {"1", "true", "yes", "on"} or bool(
        os.environ.get("RENDER_SERVICE_ID")
    )



def describe_calculator_status() -> dict:
    """Probe known calculators and return import/availability status.

    Useful for agents to decide which calculator to request. Never raises.
    """
    known = ("emt", "lj", "morse", "kim", "orb", "nequix", "xnn")
    status = {}
    for key in known:
        ok, reason = _probe_import(key)
        status[key] = {"available": ok, "reason": reason}
    return {
        "calculators": status,
        "render_limited": _host_blocks_heavy_calculators(),
    }


def _probe_import(calculator_key: str) -> tuple[bool, str | None]:
    try:
        if calculator_key == "emt":
            from ase.calculators.emt import EMT  # noqa: F401
            EMT()
        elif calculator_key == "lj":
            from ase.calculators.lj import LennardJones  # noqa: F401
            LennardJones()
        elif calculator_key == "morse":
            from ase.calculators.morse import MorsePotential  # noqa: F401
            MorsePotential()
        elif calculator_key == "kim":
            if _host_blocks_heavy_calculators():
                return False, "KIM API library is not installed in the Render image"
            from ase.calculators.kim.kim import KIM  # noqa: F401
            return False, "importable only; KIM is not marked available until a model initializes"
        elif calculator_key == "orb":
            if _host_blocks_heavy_calculators():
                return False, "Orb needs PyTorch and weights; that exceeds the 512 MB Render dyno"
            import orb_models  # noqa: F401
        elif calculator_key == "nequix":
            if _host_blocks_heavy_calculators():
                return False, "Nequix needs JAX; that exceeds the 512 MB Render dyno"
            import nequix  # noqa: F401
        elif calculator_key == "xnn":
            if _host_blocks_heavy_calculators():
                return False, "xnn needs PyTorch; that exceeds the 512 MB Render dyno"
            import xnn.common.deploy  # noqa: F401
        else:
            return False, f"unknown calculator {calculator_key}"
    except Exception as exc:
        return False, str(exc)
    return True, None


def describe_calculator_workspace() -> dict:
    """Describe calculator, integrator, and structure capabilities."""
    from mcp_atomictoolkit.structure_operations import MANIPULATE_OPERATIONS, STRUCTURE_TYPES

    calculators = {}
    for key in ANALYTICAL_CANDIDATES + MLIP_CANDIDATES:
        available, error = _probe_import(key)
        payload = {"available": available, "usable": available}
        if error:
            payload["error"] = error
            payload["usable"] = False
        if key == "emt":
            payload["supported_elements"] = sorted(EMT_SUPPORTED_ELEMENTS)
        calculators[key] = payload
    return {
        "default_calculator": DEFAULT_CALCULATOR_NAME,
        "auto_order": list(_auto_candidates(None)),
        "render_calculators": list(ANALYTICAL_CANDIDATES),
        "host": {
            "memory_limit_mb": 512 if _render_limited() else None,
            "disk": "ephemeral" if _render_limited() else "persistent",
            "note": "Render can run ASE analytical potentials. Torch/JAX MLIPs and OpenKIM are not in the 512 MB image.",
        },
        "calculators": calculators,
        "integrators": list(INTEGRATORS),
        "structure_types": list(STRUCTURE_TYPES),
        "manipulate_operations": list(MANIPULATE_OPERATIONS),
        "discovery_models": __import__(
            "mcp_atomictoolkit.discovery_calculators",
            fromlist=["describe_discovery_models"],
        ).describe_discovery_models(),
    }
