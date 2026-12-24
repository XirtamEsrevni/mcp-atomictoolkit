# MCP Atomic Toolkit

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP-7A3EFF)](https://modelcontextprotocol.io/)
[![tests](https://github.com/XirtamEsrevni/mcp-atomictoolkit/actions/workflows/tests.yml/badge.svg)](https://github.com/XirtamEsrevni/mcp-atomictoolkit/actions/workflows/tests.yml)

> [!NOTE]
> This project is under active development. Interfaces and behavior may evolve.

A FastMCP server for **atomistic modeling workflows** powered by ASE, pymatgen, and modern ML interatomic potentials.

It gives MCP clients a practical toolkit for:
- building and importing structures,
- editing cells (strain, supercell) and defects (vacancy, substitution, interstitial),
- running geometry optimization + NVE/NVT/NPT molecular dynamics,
- estimating bulk modulus,
- analyzing structures/trajectories,
- and downloading generated artifacts (data + plots).

---

## ✨ Why this repo

If you need atomistic workflows exposed as MCP tools (instead of hand-wiring scripts), this project gives you:

- **ready-to-call MCP tools** for common simulation tasks,
- **file-first outputs** that are easy to inspect/reuse,
- **artifact download URLs** so clients don’t need binary blobs in chat context,
- **analytical fits** (LJ/Morse/Buckingham) that work on free hosts like Render,
- **background jobs** for longer MD/NEB/phonon runs,
- **optional MLIPs** (KIM, ORB, Nequix) when the environment supports them.

---

## 🚀 Features

- **MCP-native workflows** via FastMCP tools
- **Structure generation**: bulk, surface, molecule, supercell, amorphous, liquid, bicrystal, polycrystal
- **Structure import** from xyz/cif/POSCAR text
- **Edits and defects**: rotate, translate, strain, supercell, wrap, vacancy, substitute, interstitial
- **Calculators**: `auto` tries `kim` → `orb` → `nequix` → ASE **EMT** (Al/Cu/Ag/Au/Ni/Pd/Pt)
- **Analytical fits**: Lennard-Jones, Morse, and Buckingham pair potentials (Render-friendly)
- **Optimization** and **single-point** energy/forces/stress
- **Molecular dynamics**: Velocity Verlet, Langevin, NVT Berendsen, **NPT Berendsen**
- **Background jobs**: MD, NEB, phonons (ASE and phonopy), with `get_job` / `list_jobs` / `cancel_job`
- **External compute**: optional Modal backend for durable long jobs (`backend="modal"` or `"auto"`)
- **Phonopy** (optional): DOS, band structure, and thermal properties (free energy, entropy, heat capacity)
- **Recipe tool** `relax_and_md_workflow` (relax then MD)
- **Isotropic bulk modulus** from a 5-point energy-vs-strain fit
- **Analysis outputs**: RDF + coordination, MSD + thermo trends, VACF + diffusion
- **Downloadable artifacts** (`xyz`, `extxyz`, `cif`, `traj`, `png`, `svg`, `csv`, `dat`, ...)
- **Interactive MCP Apps viewers** for live, manipulable 3D structures and trajectories (matterviz + 3Dmol.js fallback)
- **Registry-friendly endpoints** (`/healthz`, server card, Streamable HTTP root)

## For Agents

Copy-paste this prompt into any agent to connect and use Atomic Toolkit correctly.

### Live demo (zero install)
Endpoint: https://mcp-atomictoolkit-zlf0.onrender.com/

Claude Code / Cursor / VS Code Streamable HTTP config example:
```json
{
  "mcpServers": {
    "atomictoolkit": {
      "type": "streamable-http",
      "url": "https://mcp-atomictoolkit-zlf0.onrender.com/mcp"
    }
  }
}
```

### Docker
```bash
docker run -p 8000:8000 ghcr.io/xirtamesrevni/mcp-atomictoolkit:latest
```
Connect to http://localhost:8000/mcp (or :full for more calculators).

### Local Python / STDIO
```bash
pip install -e .
python -m mcp_atomictoolkit.mcp_server
```
Or uvicorn for HTTP. STDIO client config:
```json
{
  "mcpServers": {
    "atomictoolkit": {
      "command": "python",
      "args": ["-m", "mcp_atomictoolkit.mcp_server"]
    }
  }
}
```

### Operating instructions (mandatory)
1. Always start with `list_workspace_capabilities_workflow`.
2. Preferred order: build/import → manipulate/analyze → optimize/single-point → MD → analyze trajectory.
3. Use `download_url` artifacts; do not request binary blobs in chat.
4. Follow error `hints` and `next_action`.
5. Prefer job tools (`submit_*_job` + `get_job`) for long runs.
6. Prefer `calculator_name="auto"`.

---

## 🎨 Interactive Viewers (MCP Apps)

Structure-producing and trajectory-producing tools automatically attach an MCP Apps UI resource.

In MCP hosts that support the Apps extension (`io.modelcontextprotocol/ui`), calling tools such as:

- `build_structure_workflow`
- `import_structure_workflow`
- `manipulate_structure_workflow`
- `analyze_structure_workflow`
- `optimize_structure_workflow`
- `run_md_workflow`
- `relax_and_md_workflow`
- `analyze_trajectory_workflow`

renders a full-screen interactive viewer next to the tool result.

**Viewer features:**
- Preferred renderer: [matterviz](https://github.com/janosh/matterviz) custom elements (`<mv-structure>`, `<mv-trajectory>`) loaded from CDN
- Automatic fallback to [3Dmol.js](https://3dmol.org) if matterviz fails
- Copper-themed dark UI matching the project aesthetic
- Live metadata (formula, atom count, status)
- One-click download of the structure or trajectory artifact
- Support for CIF, POSCAR/VASP, XYZ/extXYZ, and trajectory formats

The viewer parses the tool result JSON, finds the appropriate artifact `download_url`, and loads it. No extra configuration is required on the client.

---

## 🧠 Skills Framework (inspired by AtomisticSkills)

This repository now includes a `skills/` directory that adapts the hierarchical **Workflows → Skills → Tools** pattern from [learningmatter-mit/AtomisticSkills](https://github.com/learningmatter-mit/AtomisticSkills).

- **Tools**: The existing FastMCP tools in this server.
- **Skills**: Self-contained `SKILL.md` tutorials under `skills/` that guide agents on composing those tools for research tasks (structure building, MD + analysis, etc.).
- Agents scan frontmatter, follow instructions, and use artifact download URLs for file-based workflows.

See [`skills/README.md`](skills/README.md) for the list and usage. Additional skills can be adapted from the upstream AtomisticSkills collection.

---

## ⚡ Quick Start

### 1) Requirements

- Python **3.11+**

### 2) Install

Core install does **not** require the OpenKIM C++ API:

```bash
pip install -r requirements.txt
```

or:

```bash
pip install -e .
```

Optional extras:

```bash
pip install -e ".[kim]"          # OpenKIM
pip install -e ".[mlip]"         # ORB + Nequix
pip install -e ".[full]"         # kim + mlip
pip install -e ".[phonopy]"      # phonopy DOS/bands
pip install -e ".[test]"         # pytest
```

### 3) Run locally

HTTP (recommended for most clients):

```bash
uvicorn mcp_atomictoolkit.http_app:app --host 0.0.0.0 --port 10000
```

or:

```bash
python main.py
```

STDIO:

```bash
python -m mcp_atomictoolkit.mcp_server
```

### 4) Smoke check

```bash
curl http://localhost:10000/healthz
```

---

## 🧰 Tooling Overview

Main MCP tools exposed by the server:

- `list_workspace_capabilities_workflow`
- `build_structure_workflow`
- `import_structure_workflow`
- `manipulate_structure_workflow`
- `analyze_structure_workflow`
- `write_structure_workflow`
- `optimize_structure_workflow`
- `single_point_workflow`
- `estimate_elastic_workflow`
- `run_md_workflow`
- `relax_and_md_workflow`
- `analyze_trajectory_workflow`
- `autocorrelation_workflow`
- plus job tools, fits, phonons, catalog, etc.

**Background jobs**
- `submit_md_job` / `get_job` / `list_jobs` / `cancel_job`
- `submit_neb_job`
- `submit_phonon_job` / `submit_phonon_bands_job` (ASE finite-displacement)
- `submit_phonopy_job` / `submit_phonopy_bands_job` (phonopy DOS / bands + thermal; requires phonopy, disabled on Render)
- `list_xnn_models_workflow` — lists available MolSSI xnn foundation models (requires optional `[xnn]` extra)
- `describe_calculator_status_workflow` — probes emt / lj / morse / kim / orb / nequix / xnn and reports which are importable on this host

**Recipes & analysis**
- `equation_of_state_workflow`
- `vacancy_formation_workflow`
- `surface_energy_workflow`
- `add_adsorbate_workflow`
- `convert_structure_workflow` / `standardize_cell_workflow`
- `fit_lj_and_save` / `fit_morse_and_save` / `fit_buckingham_and_save`
- `batch_single_point` / `batch_optimize`
- `coordination_analysis` / `structure_rmsd`
- `export_lammps_data`
- `list_catalog_entries` / `list_registered_calculators`

Legacy aliases are also registered: `build_structure`, `read_structure_file`, `write_structure_file`, `optimize_with_mlip`.

Call `list_workspace_capabilities_workflow` first from an agent. It reports which calculators imported, EMT element support, integrators, structure types, and edit operations.

See `src/mcp_atomictoolkit/mcp_server.py` and `extra_tools.py` for the full set.

---

## 🌐 Endpoints

- `GET /healthz` — liveness + capability snapshot
- `GET /` — Streamable HTTP MCP root
- Artifact downloads under `/artifacts/...`

---

## 📦 Deployment

See also: [docs/compute.md](docs/compute.md), [docs/storage.md](docs/storage.md), [docs/datasets.md](docs/datasets.md), [docs/fitting.md](docs/fitting.md).


### Render

See `render.yaml`. The free tier works with EMT + analytical fits.

### Docker

```bash
docker build -t mcp-atomictoolkit .
docker run -p 10000:10000 mcp-atomictoolkit
```

Pre-built images on GHCR: `ghcr.io/xirtamesrevni/mcp-atomictoolkit:latest` and `:full`.

---

## 🗂️ Project Structure

```
src/mcp_atomictoolkit/
  mcp_server.py          # FastMCP tool definitions
  extra_tools.py         # Registration of recipe / job / analysis tools
  http_app.py            # Starlette app + routing/endpoints
  ui_apps.py             # MCP Apps interactive structure/trajectory viewer
  workflows/core.py      # High-level workflow orchestration
  workflows/phonopy_job.py  # Phonopy DOS + bands/thermal
  analysis/              # Structure/trajectory/VACF analysis logic
  structure_operations.py
  optimizers.py
  md_runner.py
  artifact_store.py      # Download artifact registration + URLs
skills/                  # Adapted AtomisticSkills-style tutorials (SKILL.md)
  README.md
  general-atomictoolkit-setup/
  mat-structure-workflow/
  mat-md-analysis/
```

---

## 🧪 Workflow Notes (for MCP clients)

### Structure building coverage

`build_structure_workflow` supports bulk crystals, surfaces, molecules, supercells, amorphous, liquid, bicrystal, and polycrystal via ASE + pymatgen helpers.

### Edits and defects

`manipulate_structure_workflow` covers rotate, translate, strain, supercell, wrap, vacancy, substitute, and interstitial.

### Optimization options

`optimize_structure_workflow` uses ASE optimizers (BFGS, FIRE, etc.) with the selected calculator.

### Single-point and elasticity

`single_point_workflow` returns energy, forces, and stress.

`estimate_elastic_workflow` fits E(strain) at five isotropic strains and returns `bulk_modulus_GPa` plus `calculator_used`.

### MD integrators / ensembles

`run_md_workflow` supports:

- `velocityverlet` / `nve` (NVE)
- `langevin` / `nvt-langevin` (NVT)
- `nvt` / `nvt-berendsen` (NVT)
- `npt` / `npt-berendsen` (NPT; `pressure_GPa`, `taup`)

`relax_and_md_workflow` chains optimization then MD.

Every energy/MD result includes `calculator_requested`, `calculator_used`, and `calculator_fallbacks` so an EMT copper run is not mistaken for an MLIP result.

### Phonons

- ASE finite-displacement: `submit_phonon_job` (DOS), `submit_phonon_bands_job` (bands)
- Phonopy (optional, disabled on Render): `submit_phonopy_job` (DOS), `submit_phonopy_bands_job` (bands + thermal properties CSV/PNG)

---

## 📈 GitHub Pulse

### Star history

[![Star History Chart](https://api.star-history.com/svg?repos=XirtamEsrevni/mcp-atomictoolkit&type=Date)](https://star-history.com/#XirtamEsrevni/mcp-atomictoolkit&Date)

---

## 🤝 Contributing

- Keep outputs file-based and artifact-friendly.
- When adding tools, usually update both:
  - `workflows/core.py` or the relevant module
  - `extra_tools.py` (registration)
  - `http_app.py` `TOOL_NAMES`
- Preserve `http_app.py` compatibility behavior unless intentionally changing deployment contracts.

---

## 📄 License

MIT — see `LICENSE`.


## MCP Protocol

This server targets the **2026-07-28** MCP revision via FastMCP 4.x. It supports stateless requests and remains compatible with older handshake-era clients.
