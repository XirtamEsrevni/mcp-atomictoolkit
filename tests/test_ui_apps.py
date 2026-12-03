"""Tests for the MCP Apps structure/trajectory viewer."""

import asyncio

from mcp_atomictoolkit.ui_apps import (
    STRUCTURE_VIEW_HTML,
    STRUCTURE_VIEW_URI,
    register_ui_apps,
    structure_app,
)


def test_structure_view_uri_is_stable():
    assert STRUCTURE_VIEW_URI == "ui://atomictoolkit/structure-viewer.html"


def test_structure_view_html_contains_expected_pieces():
    html = STRUCTURE_VIEW_HTML
    assert "<!DOCTYPE html>" in html
    assert "mv-structure" in html
    assert "mv-trajectory" in html
    assert "3Dmol" in html or "3dmol" in html.lower()
    assert "#c4896a" in html  # copper accent
    assert "matterviz" in html


def test_structure_app_config():
    cfg = structure_app()
    assert cfg.resource_uri == STRUCTURE_VIEW_URI


def test_register_ui_apps_does_not_raise():
    """Smoke test that registration succeeds and the resource is present."""
    from fastmcp import FastMCP

    mcp = FastMCP("test-ui")
    register_ui_apps(mcp)

    resources = asyncio.run(mcp.list_resources())
    uris = {getattr(r, "uri", None) or str(r) for r in resources}
    assert STRUCTURE_VIEW_URI in uris or any(STRUCTURE_VIEW_URI in str(r) for r in resources)
