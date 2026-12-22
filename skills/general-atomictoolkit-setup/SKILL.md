---
name: general-atomictoolkit-setup
description: Start the MCP Atomic Toolkit server and verify capabilities
---

# General Atomic Toolkit Setup

## Prerequisites
- Python 3.11+
- pip install -r requirements.txt or pip install -e .

## Steps

1. Start the HTTP server:
   ```bash
   uvicorn mcp_atomictoolkit.http_app:app --host 0.0.0.0 --port 10000
   ```

2. Health check:
   Call the `/healthz` endpoint or use tools after connection.

3. List capabilities:
   Use `list_workspace_capabilities_workflow` to see available calculators (auto falls back to EMT), integrators, and structure operations.

Default calculator is `auto` (kim → orb → nequix → EMT for supported elements).
