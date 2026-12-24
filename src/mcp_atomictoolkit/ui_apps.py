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
  <title>Atomic Toolkit Gallery</title>
  <style>
    :root {
      --bg: #0c0b0a; --surface: #141416; --copper: #c4896a;
      --cream: #e8e2d9; --muted: #9a9186; --border: #2a2826;
    }
    html, body { margin: 0; padding: 0; height: 100%; background: var(--bg); color: var(--cream);
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; overflow: hidden; }
    #app { display: flex; flex-direction: column; height: 100%; }
    header { display: flex; align-items: center; justify-content: space-between;
      padding: 0.6rem 1rem; background: var(--surface); border-bottom: 1px solid var(--border); flex-shrink: 0; }
    header h1 { margin: 0; font-size: 0.95rem; font-weight: 600; }
    header h1 span.copper { color: var(--copper); }
    .meta { font-size: 0.75rem; color: var(--muted); text-align: right; }
    #tabs { display: flex; gap: 4px; padding: 6px 10px; background: var(--surface);
      border-bottom: 1px solid var(--border); overflow-x: auto; flex-shrink: 0; }
    .tab { background: transparent; color: var(--muted); border: 1px solid var(--border);
      border-radius: 6px; padding: 4px 10px; font-size: 12px; cursor: pointer; white-space: nowrap; }
    .tab.active { color: var(--cream); border-color: var(--copper); background: #1c1a18; }
    #toolbar { display: flex; gap: 8px; align-items: center; padding: 4px 10px; font-size: 12px;
      color: var(--muted); background: #10100f; border-bottom: 1px solid var(--border); flex-shrink: 0; }
    #toolbar label { cursor: pointer; }
    #stage { flex: 1; display: flex; min-height: 0; }
    #viewer-container, #plot-pane { flex: 1; position: relative; background: #111; min-width: 0; }
    #plot-pane { display: none; border-left: 1px solid var(--border); align-items: center; justify-content: center; }
    #plot-pane img { max-width: 100%; max-height: 100%; object-fit: contain; }
    #status { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
      color: var(--muted); font-size: 0.9rem; pointer-events: none; }
    mv-structure, mv-trajectory, #d3mol-viewer { width: 100%; height: 100%; display: block; }
    .error { color: #e07a5f; padding: 1rem; white-space: pre-wrap; }
    #downloads { display: none; padding: 12px; overflow: auto; font-size: 13px; }
    #downloads a { color: var(--copper); }
  </style>
</head>
<body>
  <div id="app">
    <header>
      <h1><span class="copper">Atomic Toolkit</span></h1>
      <div class="meta" id="meta">Waiting for result</div>
    </header>
    <div id="tabs"></div>
    <div id="toolbar">
      <label><input type="checkbox" id="dual" /> Dual view (3D + plot)</label>
      <span id="meta-energy">Energy: —</span>
      <span id="meta-forces">Forces: —</span>
      <span id="meta-frames">Frames: —</span>
    </div>
    <div id="stage">
      <div id="viewer-container"><div id="status">Loading viewer…</div></div>
      <div id="plot-pane"></div>
      <div id="downloads"></div>
    </div>
  </div>
  <script type="module">
    import { App } from "https://unpkg.com/@modelcontextprotocol/ext-apps@0.4.0/app-with-deps";
    const app = new App({ name: "Atomic Toolkit Gallery", version: "1.1.0" });
    const container = document.getElementById("viewer-container");
    const plotPane = document.getElementById("plot-pane");
    const downloads = document.getElementById("downloads");
    const statusEl = document.getElementById("status");
    const metaEl = document.getElementById("meta");
    const tabsEl = document.getElementById("tabs");
    const dualEl = document.getElementById("dual");
    let currentArtifacts = [];
    let activeIndex = 0;

    function setStatus(msg, isError) {
      statusEl.textContent = msg;
      statusEl.className = isError ? "error" : "";
      statusEl.style.display = msg ? "flex" : "none";
    }
    function clearViewer() {
      container.querySelectorAll("mv-structure, mv-trajectory, #d3mol-viewer, canvas, img").forEach(el => el.remove());
    }
    function isPlot(a) {
      const url = (a.download_url || "").toLowerCase();
      const t = (a.artifact_type || "").toLowerCase();
      return t === "plot" || t === "image" || /\.(png|svg|jpg|jpeg|webp)$/.test(url);
    }
    function isTrajectory(url, artifact) {
      if (artifact && artifact.artifact_type === "trajectory") return true;
      const lower = (url || "").toLowerCase();
      return lower.endsWith(".traj") || lower.includes("trajectory") || lower.includes("_md.");
    }
    function isStructure(a) {
      const url = (a.download_url || "").toLowerCase();
      const t = (a.artifact_type || "").toLowerCase();
      return t === "structure" || /\.(ext)?xyz$|\.cif$|\.poscar$|\.vasp$/.test(url);
    }
    function labelFor(a) {
      if (a.label) return String(a.label).replace(/_/g, " ");
      const name = (a.download_url || "").split("/").pop() || "item";
      return decodeURIComponent(name.split("?")[0]);
    }
    async function renderWithMatterviz(url, traj) {
      if (!customElements.get("mv-structure")) {
        await import("https://cdn.jsdelivr.net/npm/matterviz/dist/elements/matterviz-elements.js");
      }
      clearViewer();
      const el = document.createElement(traj ? "mv-trajectory" : "mv-structure");
      el.setAttribute("source", url);
      el.style.width = "100%"; el.style.height = "100%";
      if (traj) el.setAttribute("auto_play", "");
      container.appendChild(el);
      setStatus("");
    }
    function guessFormat(url) {
      const lower = (url || "").toLowerCase();
      if (lower.endsWith(".cif")) return "cif";
      if (lower.endsWith(".poscar") || lower.endsWith(".vasp")) return "vasp";
      return "xyz";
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
      const data = await resp.text();
      const viewer = $3Dmol.createViewer(viewerDiv, { backgroundColor: "#0c0b0a" });
      viewer.addModel(data, formatHint || "xyz");
      viewer.setStyle({}, { stick: {}, sphere: { scale: 0.3 } });
      viewer.zoomTo(); viewer.render();
      setStatus("");
    }
    function showPlot(url) {
      clearViewer();
      plotPane.innerHTML = "";
      const img = document.createElement("img");
      img.src = url;
      img.alt = "plot";
      img.style.maxWidth = "100%"; img.style.maxHeight = "100%"; img.style.objectFit = "contain";
      if (dualEl.checked) {
        plotPane.style.display = "flex";
        plotPane.appendChild(img);
        container.style.display = "block";
      } else {
        plotPane.style.display = "none";
        container.style.display = "block";
        img.style.position = "absolute"; img.style.inset = "0"; img.style.margin = "auto";
        container.appendChild(img);
      }
      setStatus("");
    }
    function showDownloads() {
      clearViewer();
      plotPane.style.display = "none";
      container.style.display = "none";
      downloads.style.display = "block";
      downloads.innerHTML = "<strong>Downloads</strong><ul>" +
        currentArtifacts.filter(a => a._kind !== "downloads").map(a =>
          '<li><a href="' + a.download_url + '" target="_blank" rel="noopener">' + labelFor(a) + "</a></li>"
        ).join("") + "</ul>";
      setStatus("");
    }
    async function renderArtifact(a) {
      const url = a.download_url;
      const traj = a._kind === "trajectory" || isTrajectory(url, a);
      setStatus(traj ? "Loading trajectory…" : "Loading structure…");
      try { await renderWithMatterviz(url, traj); }
      catch (mvErr) {
        try { await renderWith3Dmol(url, guessFormat(url)); }
        catch (d3Err) { setStatus("Viewer error: " + (d3Err.message || d3Err), true); }
      }
    }
    async function activate(index) {
      activeIndex = index;
      Array.from(tabsEl.children).forEach((t, i) => t.classList.toggle("active", i === index));
      const a = currentArtifacts[index];
      if (!a) return;
      downloads.style.display = "none";
      container.style.display = "block";
      if (a._kind === "downloads") { showDownloads(); return; }
      if (a._kind === "plot" || isPlot(a)) {
        if (dualEl.checked) {
          const struct = currentArtifacts.find(x => x._kind === "structure" || x._kind === "trajectory");
          if (struct && struct !== a) {
            plotPane.style.display = "flex";
            plotPane.innerHTML = '<img src="' + a.download_url + '" alt="plot" />';
            if (!container.querySelector("mv-structure, mv-trajectory, #d3mol-viewer")) {
              await renderArtifact(struct);
            }
            return;
          }
        }
        showPlot(a.download_url);
        return;
      }
      plotPane.style.display = "none";
      await renderArtifact(a);
    }
    function buildTabs(artifacts) {
      tabsEl.innerHTML = "";
      artifacts.forEach((a, i) => {
        const btn = document.createElement("button");
        btn.className = "tab" + (i === 0 ? " active" : "");
        btn.textContent = labelFor(a);
        btn.onclick = () => activate(i);
        tabsEl.appendChild(btn);
      });
    }
    dualEl.onchange = () => activate(activeIndex);

    app.ontoolresult = async ({ content }) => {
      try {
        const textItem = content && content.find(c => c.type === "text");
        if (!textItem || !textItem.text) { setStatus("No result data", true); return; }
        let result;
        try { result = JSON.parse(textItem.text); } catch { setStatus("Could not parse tool result", true); return; }
        const formula = result.formula || (result.info && result.info.formula) || "";
        const nAtoms = result.num_atoms || (result.info && result.info.num_atoms) || "";
        const status = result.status || "ok";
        metaEl.innerHTML = [formula && ("<strong>" + formula + "</strong>"), nAtoms && (nAtoms + " atoms"), status].filter(Boolean).join(" · ");
        const energy = result.energy || (result.result && result.result.energy) || result.potential_energy || result.diffusion_coefficient;
        const forces = result.forces || (result.result && result.result.forces);
        const nframes = result.n_frames || result.frames;
        document.getElementById("meta-energy").textContent = (energy != null) ? ("Value: " + Number(energy).toPrecision(4)) : "Energy: —";
        document.getElementById("meta-forces").textContent = Array.isArray(forces) ? ("Forces: " + forces.length) : "Forces: —";
        document.getElementById("meta-frames").textContent = (nframes != null) ? ("Frames: " + nframes) : "Frames: —";

        const raw = result.artifacts || [];
        const items = [];
        for (const a of raw) {
          if (!a.download_url) continue;
          if (isPlot(a)) items.push(Object.assign({}, a, { _kind: "plot" }));
          else if (isTrajectory(a.download_url, a)) items.push(Object.assign({}, a, { _kind: "trajectory" }));
          else if (isStructure(a)) items.push(Object.assign({}, a, { _kind: "structure" }));
          else items.push(Object.assign({}, a, { _kind: "other" }));
        }
        const order = { structure: 0, trajectory: 1, plot: 2, other: 3 };
        items.sort((a, b) => (order[a._kind] || 9) - (order[b._kind] || 9));
        if (items.length) items.push({ label: "Downloads", download_url: "#", _kind: "downloads" });
        currentArtifacts = items;
        if (!items.length) { setStatus("No viewable artifacts", true); return; }
        buildTabs(items);
        await activate(0);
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
