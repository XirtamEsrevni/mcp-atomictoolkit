"""Tests for describe_calculator_status."""

from mcp_atomictoolkit.calculators import describe_calculator_status


def test_describe_calculator_status_includes_known():
    result = describe_calculator_status()
    assert "calculators" in result
    for key in ("emt", "lj", "morse", "kim", "orb", "nequix", "xnn"):
        assert key in result["calculators"]
        assert "available" in result["calculators"][key]
    assert "render_limited" in result
