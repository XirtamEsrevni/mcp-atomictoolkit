"""MCP Apps interactive viewers for atomic structures and trajectories.

Uses matterviz custom elements (preferred) with 3Dmol.js fallback.
Tools that produce structures or trajectories declare the UI resource
so MCP Apps-capable hosts render a live, manipulable 3D view.
"""

from __future__ import annotations

from typing import Any, Optional

try:
    from fastmcp.apps import AppConfig, ResourceCSP
    _APPS_OK = True
except Exception:  # pragma: no cover
    AppConfig = None  # type: ignore
    ResourceCSP = None  # type: ignore
    _APPS_OK = False

STRUCTURE_VIEW_URI = "ui://atomictoolkit/structure-viewer.html"

if _APPS_OK:
    VIEW_CSP = ResourceCSP(
        resource_domains=[
            "https://cdn.jsdelivr.net",
            "https://unpkg.com",
            "https://3Dmol.org",
        ],
        connect_domains=[
            "https://cdn.jsdelivr.net",
            "https://unpkg.com",
            "https://3Dmol.org",
            # Artifact download_urls resolve to the MCP server origin.
            # Public demo origin plus wildcard so local / other deployments work.
            "https://mcp-atomictoolkit-zlf0.onrender.com",
            "*",
        ],
    )
else:
    VIEW_CSP = None

STRUCTURE_VIEW_HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="color-scheme" content="dark light" />
  <title>Atomic Structure Viewer</title>
  <style>
    :root {
      --bg: #0c0b0a;
      --surface: #141416;
      --copper: #c4896a;
      --cream: #e8e2d9;
      --muted: #9a9186;
      --border: #2a2826;
    }
    html, body {
      margin: 0; padding: 0; height: 100%;
      background: var(--bg); color: var(--cream);
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      overflow: hidden;
    }
    #app { display: flex; flex-direction: column; height: 100%; }
    header {
      display: flex; align-items: center; justify-content: space-between;
      padding: 0.75rem 1rem; background: var(--surface);
      border-bottom: 1px solid var(--border); flex-shrink: 0;
    }
    header h1 { margin: 0; font-size: 0.95rem; font-weight: 600; }
    header h1 span.copper { color: var(--copper); }
    .meta { font-size: 0.75rem; color: var(--muted); text-align: right; }
    #viewer-container { flex: 1; position: relative; background: #111; }
    #status {
      position: absolute; inset: 0; display: flex;
      align-items: center; justify-content: center;
      color: var(--muted); font-size: 0.9rem; pointer-events: none;
    }
    mv-structure, mv-trajectory, #d3mol-viewer { width: 100%; height: 100%; display: block; }
    .error { color: #e07a5f; padding: 1rem; white-space: pre-wrap; }
  </style>
</head>
<body>
  <div id="app">
    <header>
      <h1><span class="copper">⚛</span> Atomic Toolkit</h1>
      <div class="meta" id="meta">Waiting for structure…</div>
    </header>
    <div id="metadata-bar" style="padding:6px 10px;font-size:12px;color:#c5c8ce;background:#141416;border-bottom:1px solid #2a2a2e;">
        <span id="meta-energy">Energy: —</span>
        &nbsp;|&nbsp;
        <span id="meta-forces">Forces: —</span>
        &nbsp;|&nbsp;
        <span id="meta-frames">Frames: —</span>
      </div>
      <div id="viewer-container">
      <div id="status">Loading viewer…</div>
    </div>
  </div>
  <script type="module">
    import { App } from "https://unpkg.com/@modelcontextprotocol/ext-apps@0.4.0/app-with-deps";
    const app = new App({ name: "Atomic Structure Viewer", version: "1.0.0" });
    const container = document.getElementById("viewer-container");
    const statusEl = document.getElementById("status");
    const metaEl = document.getElementById("meta");
    function setStatus(msg, isError = false) {
      statusEl.textContent = msg;
      statusEl.className = isError ? "error" : "";
      statusEl.style.display = msg ? "flex" : "none";
    }
    function clearViewer() {
      container.querySelectorAll("mv-structure, mv-trajectory, #d3mol-viewer, canvas").forEach(el => el.remove());
    }
    async function renderWithMatterviz(url, isTrajectory) {
      if (!customElements.get("mv-structure")) {
        await import("https://cdn.jsdelivr.net/npm/matterviz/dist/elements/matterviz-elements.js");
      }
      clearViewer();
      const el = document.createElement(isTrajectory ? "mv-trajectory" : "mv-structure");
      el.setAttribute("source", url);
      el.style.width = "100%"; el.style.height = "100%";
      if (isTrajectory) el.setAttribute("auto_play", "");
      container.appendChild(el);
      setStatus("");
    }
    async function renderWith3Dmol(url, formatHint) {
      if (!window.$3Dmol) {
        await new Promise((resolve, reject) => {
          const s = document.createElement("script");
          s.src = "https://3Dmol.org/build/3Dmol-min.js";
          s.onload = resolve; s.onerror = reject;
          document.head.appendChild(s);
        });
      }
      clearViewer();
      const viewerDiv = document.createElement("div");
      viewerDiv.id = "d3mol-viewer";
      viewerDiv.style.width = "100%"; viewerDiv.style.height = "100%";
      container.appendChild(viewerDiv);
      const resp = await fetch(url);
      if (!resp.ok) throw new Error("Failed to fetch structure: " + resp.status);
      const data = await resp.text();
      const viewer = $3Dmol.createViewer(viewerDiv, { backgroundColor: "#0c0b0a" });
      viewer.addModel(data, formatHint || "xyz");
      viewer.setStyle({}, { stick: {}, sphere: { scale: 0.3 } });
      viewer.zoomTo(); viewer.render();
      setStatus("");
    }
    function guessFormat(url) {
      const lower = url.toLowerCase();
      if (lower.endsWith(".cif")) return "cif";
      if (lower.endsWith(".poscar") || lower.endsWith(".vasp")) return "vasp";
      return "xyz";
    }
    function isTrajectory(url, artifact) {
      // Prefer explicit metadata over URL heuristics.
      if (artifact?.artifact_type === "trajectory") return true;
      const lower = (url || "").toLowerCase();
      return lower.endsWith(".traj") || lower.includes("/traj.") || lower.includes("trajectory.");
    }
    app.ontoolresult = async ({ content }) => {
      try {
        const textItem = content?.find(c => c.type === "text");
        if (!textItem?.text) { setStatus("No result data", true); return; }
        let result;
        try { result = JSON.parse(textItem.text); } catch { setStatus("Could not parse tool result", true); return; }
        const formula = result.formula || result.info?.formula || "";
        const nAtoms = result.num_atoms || result.info?.num_atoms || "";
        const status = result.status || "success";
        metaEl.innerHTML = [formula && `<strong>${formula}</strong>`, nAtoms && `${nAtoms} atoms`, status !== "success" && status].filter(Boolean).join(" · ");
        const artifacts = result.artifacts || [];
        const structureArt = artifacts.find(a => a.artifact_type === "structure" || /\.(ext)?xyz$|\.cif$|\.poscar$|\.vasp$/i.test(a.download_url || ""));
        const trajArt = artifacts.find(a => isTrajectory(a.download_url || "", a));
        const target = trajArt || structureArt;
        if (!target?.download_url) { setStatus("No structure or trajectory artifact found", true); return; }
        try {
          const result = toolResult || {};
          const energy = result.energy ?? result.result?.energy ?? result.potential_energy;
          const forces = result.forces ?? result.result?.forces;
          const nframes = result.n_frames ?? result.frames ?? (traj ? "trajectory" : "1");
          const elE = document.getElementById("meta-energy");
          const elF = document.getElementById("meta-forces");
          const elN = document.getElementById("meta-frames");
          if (elE) elE.textContent = energy != null ? `Energy: ${Number(energy).toFixed(4)} eV` : "Energy: —";
          if (elF) elF.textContent = Array.isArray(forces) ? `Forces: ${forces.length} vectors` : "Forces: —";
          if (elN) elN.textContent = `Frames: ${nframes}`;
        } catch (e) { /* non-fatal */ }
        const url = target.download_url;
        const traj = isTrajectory(url, target);
        setStatus(traj ? "Loading trajectory…" : "Loading structure…");
        try { await renderWithMatterviz(url, traj); }
        catch (mvErr) {
          console.warn("matterviz failed, falling back to 3Dmol:", mvErr);
          try { await renderWith3Dmol(url, guessFormat(url)); }
          catch (d3Err) { setStatus("Viewer error: " + (d3Err.message || d3Err), true); }
        }
      } catch (err) { setStatus("Error: " + (err.message || err), true); }
    };
    await app.connect();
    setStatus("Ready — waiting for tool result");
  </script>
</body>
</html>'''


def register_ui_apps(mcp: Any) -> None:
    """Register the structure viewer UI resource. Safe against test fakes."""
    if not _APPS_OK or mcp is None or not hasattr(mcp, "resource"):
        return
    try:
        @mcp.resource(
            STRUCTURE_VIEW_URI,
            app=AppConfig(csp=VIEW_CSP),
        )
        def structure_viewer() -> str:
            """Interactive 3D atomic structure / trajectory viewer (MCP Apps)."""
            return STRUCTURE_VIEW_HTML
    except Exception:
        # Test doubles or older FastMCP may not support the app= kwarg
        pass


def structure_app() -> Optional[Any]:
    """AppConfig that points tools at the structure viewer, or None if unavailable."""
    if not _APPS_OK:
        return None
    return AppConfig(resource_uri=STRUCTURE_VIEW_URI)
