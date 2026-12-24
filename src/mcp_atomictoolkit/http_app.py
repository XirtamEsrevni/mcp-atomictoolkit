from __future__ import annotations

import os

os.environ.setdefault("JAX_PLUGINS", "")
os.environ.setdefault("JAX_SKIP_JAXLIB_PJRT_CUDA_PLUGIN", "1")
os.environ.setdefault("JAX_SKIP_JAXLIB_PJRT_ROCM_PLUGIN", "1")
os.environ.setdefault("JAX_PLATFORMS", "cpu")
os.environ.setdefault("JAX_PLATFORM_NAME", "cpu")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")
os.environ.setdefault("JAX_CUDA_VISIBLE_DEVICES", "")

from pathlib import Path

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, RedirectResponse, Response
from starlette.routing import Mount, Route

from mcp_atomictoolkit.artifact_store import artifact_store, reset_request_base_url, set_request_base_url
from mcp_atomictoolkit.extra_tools import register_extra_tools
from mcp_atomictoolkit.mcp_server import _run_tool, mcp

register_extra_tools(mcp, _run_tool)


class _PathRewriteApp:
    """ASGI adapter that rewrites incoming path before delegating."""

    def __init__(self, app, target_path: str = "/") -> None:
        self.app = app
        self.target_path = target_path

    async def __call__(self, scope, receive, send) -> None:
        rewritten_scope = dict(scope)
        rewritten_scope["path"] = self.target_path
        rewritten_scope["raw_path"] = self.target_path.encode("utf-8")
        await self.app(rewritten_scope, receive, send)


class _ArtifactBaseUrlContextApp:
    """ASGI adapter that sets request-scoped artifact base URLs."""

    def __init__(self, app) -> None:
        self.app = app
        self.lifespan = getattr(app, "lifespan", None)

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
        forwarded_proto = headers.get("x-forwarded-proto")
        forwarded_host = headers.get("x-forwarded-host")

        if forwarded_proto and forwarded_host:
            base_url = f"{forwarded_proto}://{forwarded_host}"
        else:
            host = headers.get("host", "localhost")
            scheme = scope.get("scheme", "http")
            base_url = f"{scheme}://{host}"

        token = set_request_base_url(base_url)
        try:
            await self.app(scope, receive, send)
        finally:
            reset_request_base_url(token)


class _AcceptHeaderCompatApp:
    """ASGI adapter that tolerates MCP scanners with missing Accept headers."""

    _required_accept = b"application/json, text/event-stream"

    def __init__(self, app) -> None:
        self.app = app
        self.lifespan = getattr(app, "lifespan", None)

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") == "http":
            raw_headers = list(scope.get("headers", []))
            accept_idx = next(
                (idx for idx, (name, _) in enumerate(raw_headers) if name.lower() == b"accept"),
                None,
            )
            should_rewrite = accept_idx is None
            if accept_idx is not None:
                accept_value = raw_headers[accept_idx][1].decode("latin-1").lower()
                should_rewrite = "application/json" not in accept_value

            if should_rewrite:
                if accept_idx is None:
                    raw_headers.append((b"accept", self._required_accept))
                else:
                    raw_headers[accept_idx] = (b"accept", self._required_accept)

                rewritten_scope = dict(scope)
                rewritten_scope["headers"] = raw_headers
                scope = rewritten_scope
        await self.app(scope, receive, send)


class _RootInfoApp:
    """ASGI adapter that serves a fast GET/HEAD response on the MCP root."""

    def __init__(self, app) -> None:
        self.app = app
        self.lifespan = getattr(app, "lifespan", None)

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") == "http" and scope.get("path") == "/":
            method = scope.get("method", "GET").upper()
            if method in {"GET", "HEAD"}:
                response = JSONResponse(
                    {
                        "status": "ok",
                        "service": "atomictoolkit",
                        "mcp": "streamable-http",
                    }
                )
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


_mcp_root_app = _ArtifactBaseUrlContextApp(
    _AcceptHeaderCompatApp(
        _RootInfoApp(
            mcp.http_app(
                path="/",
                transport="streamable-http",
                json_response=True,
                stateless_http=True,
            )
        )
    )
)


README_PATH = Path(__file__).resolve().parents[2] / "README.md"
TOOL_NAMES = [
    "list_tools_catalog",
    "list_workspace_capabilities_workflow",
    "list_discovery_calculators_workflow",
    "list_xnn_models_workflow",
    "describe_calculator_status_workflow",
    "build_structure_workflow",
    "import_structure_workflow",
    "convert_structure_workflow",
    "standardize_cell_workflow",
    "manipulate_structure_workflow",
    "analyze_structure_workflow",
    "write_structure_workflow",
    "optimize_structure_workflow",
    "single_point_workflow",
    "estimate_elastic_workflow",
    "equation_of_state_workflow",
    "vacancy_formation_workflow",
    "add_adsorbate_workflow",
    "run_md_workflow",
    "relax_and_md_workflow",
    "analyze_trajectory_workflow",
    "autocorrelation_workflow",
    "build_structure",
    "read_structure_file",
    "write_structure_file",
    "optimize_with_mlip",
    "create_download_artifact",
    "describe_job_limits",
    "submit_md_job",
    "get_job",
    "list_jobs",
    "cancel_job",
    "surface_energy_workflow",
    "submit_neb_job",
    "submit_phonon_job",
    "submit_phonon_bands_job",
    "submit_phonopy_job",
    "submit_phonopy_bands_job",
    "generate_lattice_scan_dataset",
    "generate_dataset_from_trajectory",
    "generate_strained_dataset",
    "generate_vacancy_dataset",
    "curate_dataset",
    "assess_dataset",
    "fit_simple_ridge",
    "store_artifact",
    "get_stored_artifact",
    "list_stored_artifacts",
    "run_end_to_end_recipe",
    "fit_lj_and_save",
    "fit_morse_and_save",
    "fit_buckingham_and_save",
    "batch_single_point",
    "batch_optimize",
    "coordination_analysis",
    "structure_rmsd",
    "export_lammps_data",
    "list_catalog_entries",
    "list_registered_calculators",
]


def _public_base_url(request: Request) -> str:
    forwarded_proto = request.headers.get("x-forwarded-proto")
    forwarded_host = request.headers.get("x-forwarded-host")
    if forwarded_proto and forwarded_host:
        return f"{forwarded_proto}://{forwarded_host}"
    return str(request.base_url).rstrip("/")


def _cors_headers() -> dict[str, str]:
    """Headers that allow MCP App sandboxes to read artifact responses."""
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
        "Access-Control-Allow-Headers": "*",
        "Access-Control-Expose-Headers": "Content-Disposition, Content-Type, Content-Length",
    }


async def handle_healthz(request: Request) -> JSONResponse:
    import os
    object_store = "local"
    modal_ok = False
    auto_backend = "local"
    try:
        from mcp_atomictoolkit.storage import get_object_store
        object_store = get_object_store("auto").name
    except Exception:
        pass
    try:
        from mcp_atomictoolkit.compute import get_backend
        from mcp_atomictoolkit.compute.modal import modal_available
        modal_ok = bool(modal_available())
        auto_backend = get_backend("auto").name
    except Exception:
        pass
    free_tier = os.environ.get("ATOMIC_FREE_TIER", "0") == "1" or os.environ.get("RENDER") == "true"
    max_md = int(os.environ.get("ATOMIC_MAX_MD_STEPS", "40" if free_tier else "10000"))
    return JSONResponse({
        "status": "ok",
        "service": "atomictoolkit",
        "version": "0.2.2",
        "tool_count": len(TOOL_NAMES),
        "object_store": object_store,
        "modal_available": modal_ok,
        "auto_backend": auto_backend,
        "free_tier": free_tier,
        "max_md_steps": max_md,
    })


async def handle_server_card(request: Request) -> JSONResponse:
    base_url = _public_base_url(request)
    return JSONResponse(
        {
            "name": "atomictoolkit",
            "displayName": "Atomistic Toolkit MCP",
            "description": "MCP server for atomistic structure generation, defects, surfaces, elasticity, EOS, and molecular dynamics.",
            "version": "0.2.2",
            "homepage": base_url,
            "documentationUrl": f"{base_url}/docs",
            "defaultTransport": {"type": "streamable-http", "url": f"{base_url}/"},
            "capabilities": {
                "tools": {"listChanged": False},
                "prompts": {"listChanged": False},
                "resources": {"listChanged": False, "subscribe": False},
            },
            "tooling": {
                "domains": ["materials-science", "atomistic-simulation"],
                "tools": [{"name": tool} for tool in TOOL_NAMES],
                "artifactDownloadPath": f"{base_url}/artifacts/{{artifact_id}}/{{filename}}",
                "artifactFormats": [
                    "xyz", "extxyz", "traj", "cif", "vasp", "poscar",
                    "png", "svg", "eps", "pdf", "csv", "dat", "txt", "json", "log"
                ],
            },
            "transports": [
                {"type": "streamable-http", "url": f"{base_url}/"},
                {"type": "streamable-http", "url": f"{base_url}/sse/"},
            ],
        }
    )


async def handle_artifact_download(request: Request):
    if request.method == "OPTIONS":
        return Response(status_code=204, headers=_cors_headers())

    artifact_id = request.path_params["artifact_id"]
    record = artifact_store.get(artifact_id)
    if record is None or not record.filepath.exists():
        resp = JSONResponse({"error": "artifact_not_found", "artifact_id": artifact_id}, status_code=404)
        resp.headers.update(_cors_headers())
        return resp

    is_html_preview = record.filepath.suffix.lower() == ".html"
    response = FileResponse(
        path=record.filepath,
        filename=record.filepath.name,
        content_disposition_type="inline" if is_html_preview else "attachment",
        media_type="text/html; charset=utf-8" if is_html_preview else None,
    )
    response.headers.update(_cors_headers())
    return response


async def handle_docs(request: Request) -> Response:
    if not README_PATH.exists():
        return JSONResponse({"error": "documentation_not_found"}, status_code=404)
    return FileResponse(
        README_PATH,
        media_type="text/markdown; charset=utf-8",
        filename="README.md",
    )


async def handle_sse_no_slash(request: Request):
    return RedirectResponse(url="/sse/", status_code=307)


app = Starlette(
    routes=[
        Route("/docs", handle_docs),
        Route("/healthz", handle_healthz),
        Route("/.well-known/mcp/server-card.json", handle_server_card),
        Route(
            "/artifacts/{artifact_id:str}/{filename:str}",
            handle_artifact_download,
            methods=["GET", "HEAD", "OPTIONS"],
        ),
        Route("/sse", handle_sse_no_slash, methods=["GET", "HEAD", "POST", "DELETE"]),
        Mount("/sse", app=_PathRewriteApp(_mcp_root_app, target_path="/")),
        Mount("/", app=_mcp_root_app),
    ],
    lifespan=_mcp_root_app.lifespan,
)
