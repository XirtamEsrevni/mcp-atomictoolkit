"""Richer dataset assessment."""
import json
from pathlib import Path
from mcp_atomictoolkit.workflows.dataset_gen import assess_dataset


def test_assess_includes_hash_and_stats(tmp_path: Path):
    manifest = tmp_path / "m.json"
    manifest.write_text(json.dumps({
        "structures": [
            {"energy": -3.5, "forces": [0.1, -0.2, 0.05]},
            {"energy": -3.2, "max_force": 0.4},
            {"energy": -3.8},
        ]
    }))
    result = assess_dataset(str(manifest))
    assert result["status"] == "ok"
    assert result["manifest_sha256"]
    assert result["n_structures"] == 3
    assert result["energy_span"] > 0
    assert "force_max" in result
    # identical content -> identical hash
    again = assess_dataset(str(manifest))
    assert again["manifest_sha256"] == result["manifest_sha256"]
