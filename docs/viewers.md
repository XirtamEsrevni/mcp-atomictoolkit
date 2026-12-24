# MCP Apps Viewers

Structure and trajectory tools attach an interactive viewer (matterviz preferred, 3Dmol.js fallback).

## Enhancements
- Metadata bar shows energy (when present in the tool result), force-vector count, and frame count.
- Trajectory loads are labeled; structure loads show a single frame.
- CSP `connect_domains` and CORS on the artifact endpoint keep fetches working from the sandboxed iframe.

## Related
- `src/mcp_atomictoolkit/ui_apps.py`
- Artifact download endpoint in `http_app.py`
