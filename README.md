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
- **deployment-ready HTTP app** with health and server-card endpoints.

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

OpenKIM (`kimpy`) is optional. It compiles against the system KIM API, so a default install used to fail on machines without `libkim-api`.

To enable the KIM calculator:

```bash
# Debian/Ubuntu
sudo apt-get install -y libkim-api-dev pkg-config

pip install -e ".[kim]"
```

macOS (Homebrew): `brew install openkim-models kim-api` then `pip install -e ".[kim]"`.

Without the extra, use `calculator_name='auto'`, `'emt'`, `'orb'`, or `'nequix'`. Runtime code already falls back when KIM is missing. EMT covers Al, Cu, Ag, Au, Ni, Pd, and Pt.

Optional extras:
- `pip install phonopy` (or `pip install -e '.[phonopy]'`) for phonopy DOS / bands / thermal properties
- `pip install -e '.[xnn]'` (or `pip install xnns`) for the MolSSI xnn MLIP calculator (MACE, AIMNet2, NequIP, etc. via `XNNCalculator.from_pretrained`)
- `pip install -e '.[discovery]'` for Matbench Discovery MLIPs (large; blocked on Render)

### 3) Run locally

```bash
uvicorn mcp_atomictoolkit.http_app:app --host 0.0.0.0 --port 10000
```

Alternative:

```bash
python main.py
```

STDIO mode (for desktop MCP clients):

```bash
python -m mcp_atomictoolkit.mcp_server
```

> [!IMPORTANT]
> STDIO transports must keep stdout clean for JSON-RPC. Avoid `print()` or logging to stdout
> when running the server in STDIO mode.

### 4) Smoke check

```bash
curl -s http://localhost:10000/healthz
```

Expected response:

```json
{"status":"ok"}
```

---

## 🧰 Tooling Overview

Main MCP tools exposed by the server:

**Core**
- `list_workspace_capabilities_workflow`
- `list_discovery_calculators_workflow`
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

---

## 🌐 Endpoints

- `POST /` — primary MCP Streamable HTTP endpoint
- `GET /healthz` — health check
- `GET /docs` — lightweight documentation (README)
- `GET /.well-known/mcp/server-card.json` — MCP server card metadata
- `GET /artifacts/{artifact_id}/{filename}` — artifact download route
- `/sse/` — compatibility alias path mounted to the MCP app

---

## 📦 Deployment

### Render

`render.yaml` is included and ready to use.

Default start command:

```bash
uvicorn mcp_atomictoolkit.http_app:app --host 0.0.0.0 --port $PORT
```

### Docker

Pre-built images are published to GitHub Container Registry on every successful merge to `main` (after tests pass).

**Slim image** (ASE + EMT + pymatgen; recommended for free hosts and most users):

```bash
docker pull ghcr.io/xirtamesrevni/mcp-atomictoolkit:latest
docker run --rm -p 7860:7860 ghcr.io/xirtamesrevni/mcp-atomictoolkit:latest
```

**Full image** (adds OpenKIM + Orb + Nequix; requires more RAM):

```bash
docker pull ghcr.io/xirtamesrevni/mcp-atomictoolkit:full
docker run --rm -p 7860:7860 ghcr.io/xirtamesrevni/mcp-atomictoolkit:full
```

Build locally if preferred:

```bash
# slim
docker build -t mcp-atomictoolkit .
docker run --rm -p 7860:7860 mcp-atomictoolkit

# full
docker build -f Dockerfile.full -t mcp-atomictoolkit:full .
docker run --rm -p 7860:7860 mcp-atomictoolkit:full
```

After the first push, confirm the package visibility is public under the repository Packages tab if anonymous pulls fail.

---

## 🗂️ Project Structure

```text
src/mcp_atomictoolkit/
  mcp_server.py          # FastMCP tool definitions
  http_app.py            # Starlette app + routing/endpoints
  ui_apps.py             # MCP Apps interactive structure/trajectory viewer
  extra_tools.py         # Registration of recipe / job / analysis tools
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

`build_structure_workflow` supports:

- **bulk** (ASE `bulk`)
- **surface** (ASE `surface`)
- **molecule** (ASE `molecule`)
- **supercell** (multiplication of a base structure)
- **amorphous/liquid** (random packed structures)
- **bicrystal** and **polycrystal** (grain stacking/rotation)

Paste an existing geometry with `import_structure_workflow` (`xyz`, `cif`, or `poscar` text).

### Edits and defects

`manipulate_structure_workflow` operations:

- `rotate`, `translate`, `strain`, `supercell`, `wrap`
- `vacancy` (`operation_kwargs.index`)
- `substitute` (`index`, `symbol`)
- `interstitial` (`symbol`, optional `position`)

### Optimization options

`optimize_structure_workflow` exposes:

- `max_steps`, `fmax` (convergence)
- `maxstep`, `alpha` (BFGS step/damping controls)
- `constraints` (`fixed_atoms`, `fixed_bonds`, `fixed_cell`)

### Single-point and elasticity

`single_point_workflow` computes **energy**, **forces**, and **stress** (if periodic).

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
