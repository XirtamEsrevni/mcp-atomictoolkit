# MCP Apps Viewers

When the client supports MCP Apps, tools that produce structures, trajectories, or plots attach a single gallery app.

## Gallery
- Tab bar built from every artifact in the tool result.
- Structures and trajectories render in 3D (matterviz, 3Dmol.js fallback).
- Plots (thermo, MSD, RDF, VACF, and any PNG/SVG) render as images.
- Dual-view toggle places a plot beside the 3D view.
- Downloads tab lists direct links.
- Metadata bar shows energy/value, force count, and frames when present.

CSP `connect_domains` and CORS on the artifact endpoint keep fetches working from the sandboxed iframe.

## Related
- `src/mcp_atomictoolkit/ui_apps.py`
- Artifact download endpoint in `http_app.py`
