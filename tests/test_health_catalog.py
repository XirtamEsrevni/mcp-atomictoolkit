"""Tests for health endpoint enrichment and tool catalog."""

from mcp_atomictoolkit.http_app import TOOL_NAMES


def test_tool_names_includes_catalog():
    assert "list_tools_catalog" in TOOL_NAMES


def test_tool_names_nonempty():
    assert len(TOOL_NAMES) > 20
