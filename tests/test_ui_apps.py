"""Tests for the MCP Apps structure/trajectory viewer."""

import pytest

from mcp_atomictoolkit.ui_apps import (
    STRUCTURE_VIEW_HTML,
    STRUCTURE_VIEW_URI,
    structure_app,
    _APPS_OK,
)


def test_structure_view_uri_is_stable():
    assert STRUCTURE_VIEW_URI == "ui://atomictoolkit/structure-viewer.html"


def test_structure_view_html_contains_expected_pieces():
    html = STRUCTURE_VIEW_HTML
    assert "<!DOCTYPE html>" in html
    assert "mv-structure" in html
    assert "mv-trajectory" in html
    assert "3dmol" in html.lower()
    assert "#c4896a" in html  # copper accent
    assert "matterviz" in html


@pytest.mark.skipif(not _APPS_OK, reason="fastmcp.apps not available")
def test_structure_app_config():
    cfg = structure_app()
    assert cfg is not None
    assert cfg.resource_uri == STRUCTURE_VIEW_URI
