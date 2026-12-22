---
name: general-atomictoolkit-setup
description: Start the MCP Atomic Toolkit server, verify health, and list available calculators and tools.
metadata:
  category: [general]
  venv: []
---

# MCP Atomic Toolkit Setup & Capabilities

## Goal
Confirm the server is running and discover which calculators, structure types, and analysis tools are available on the current host.

## Instructions

1. Start the server (if not already running):
   ```bash
   uvicorn mcp_atomictoolkit.http_app:app --host 0.0.0.0 --port 10000
   # or: python main.py
   # STDIO: python -m mcp_atomictoolkit.mcp_server
   ```

2. Health check:
   ```bash
   curl -s http://localhost:10000/healthz
   # expected: {"status":"ok"}
   ```

3. List capabilities via MCP tool:
   - Call `list_workspace_capabilities_workflow`
   - Reports imported calculators, EMT element support, integrators, structure types, edit operations.

4. Optional: probe specific calculators with `describe_calculator_status_workflow` or `list_discovery_calculators_workflow`.

## Notes
- Core install is lightweight (ASE + pymatgen + EMT). Optional extras: `[kim]`, `[phonopy]`, `[xnn]`, `[discovery]`.
- Artifacts are served at `/artifacts/{id}/{filename}` with download URLs in tool responses.
- Interactive 3D viewers attach automatically for structure/trajectory tools in MCP Apps hosts.
