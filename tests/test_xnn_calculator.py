"""Smoke tests for the optional xnn calculator."""

import pytest

from mcp_atomictoolkit.calculators import get_xnn_calculator


def test_xnn_raises_cleanly_when_missing(monkeypatch):
    """When xnns is not installed the error is actionable."""
    monkeypatch.setattr(
        "mcp_atomictoolkit.calculators._host_blocks_heavy_calculators",
        lambda: False,
    )
    with pytest.raises(RuntimeError, match="xnn is not installed"):
        get_xnn_calculator()


def test_xnn_blocked_on_render(monkeypatch):
    monkeypatch.setattr(
        "mcp_atomictoolkit.calculators._host_blocks_heavy_calculators",
        lambda: True,
    )
    with pytest.raises(RuntimeError, match="Render"):
        get_xnn_calculator()
