"""Tests for list_xnn_models."""

import mcp_atomictoolkit.calculators as calc
from mcp_atomictoolkit.calculators import list_xnn_models


def test_list_xnn_models_when_missing(monkeypatch):
    """When xnns is not installed the error is actionable."""
    monkeypatch.setattr(calc, "_host_blocks_heavy_calculators", lambda: False)
    result = list_xnn_models()
    assert result["available"] is False
    assert "not installed" in (result.get("error") or "")


def test_list_xnn_models_blocked_on_render(monkeypatch):
    monkeypatch.setattr(calc, "_host_blocks_heavy_calculators", lambda: True)
    result = list_xnn_models()
    assert result["available"] is False
    assert "Render" in (result.get("error") or "")
