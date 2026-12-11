#!/usr/bin/env python3
"""Smoke test for Modal compute backend.

Run after:
  pip install -e '.[modal]'
  modal token set   # or modal token new
  modal deploy src/mcp_atomictoolkit/compute/modal_app.py

Then:
  python scripts/smoke_modal.py

Uses the free Starter plan credits ($30/month).
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure package is importable when run from repo root
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mcp_atomictoolkit.compute import get_backend
from mcp_atomictoolkit.compute.modal import modal_available


def main() -> int:
    print("=== Modal smoke test ===")
    if not modal_available():
        print("Modal not configured. Run: modal token new")
        return 1

    backend = get_backend("modal")
    print(f"Backend: {backend.name}")

    # Tiny dummy params – the remote function will fail cleanly if no input file,
    # but this verifies spawn + polling works.
    job_id = "smoke" + Path(__file__).stem[:4]
    params = {
        "calculator_name": "emt",
        "steps": 1,
        "timestep_fs": 1.0,
        "temperature_K": 300.0,
    }
    print(f"Submitting smoke job {job_id}...")
    result = backend.submit("md", params, job_id)
    print("Submit result:", result)

    if result.get("status") == "error":
        print("Spawn failed (expected if app not deployed).")
        print("Deploy with: modal deploy src/mcp_atomictoolkit/compute/modal_app.py")
        return 2

    external_id = result.get("external_id")
    if not external_id:
        print("No external_id returned.")
        return 3

    print(f"Polling FunctionCall {external_id}...")
    status = backend.status(job_id, external_id)
    print("Status:", status)
    print("Smoke test finished. Check Modal dashboard for the function call.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
