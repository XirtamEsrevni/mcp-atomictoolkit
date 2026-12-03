"""Tests for the MCP Apps structure/trajectory viewer."""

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
    # Smoke test: registration should succeed with a real FastMCP instance
    from fastmcp import FastMCP

    mcp = FastMCP("test-ui")
    register_ui_apps(mcp)
    # Resource should now be registered
    assert STRUCTURE_VIEW_URI in {r.uri for r in mcp.list_resources()}
