# Skills for MCP Atomic Toolkit

This directory integrates the hierarchical **Workflows → Skills → Tools** pattern from [AtomisticSkills](https://github.com/learningmatter-mit/AtomisticSkills) (MIT Learning Matter group) into the mcp-atomictoolkit MCP server.

## Hierarchy

- **Tools**: Low-level MCP tools already exposed by this server (`build_structure_workflow`, `optimize_structure_workflow`, `run_md_workflow`, `analyze_trajectory_workflow`, etc.). Strict typed I/O, artifact-friendly.
- **Skills**: Mid-level tutorials (SKILL.md) that show agents how to compose the tools for focused research tasks. No fixed I/O; the agent orchestrates.
- **Workflows**: High-level research campaigns (can be added under `.agents/workflows/` or documented in issues).

## Usage

Agents (Claude Code, Cursor, Codex, Antigravity, etc.) should:

1. Scan `skills/*/SKILL.md` frontmatter for relevant capabilities.
2. Follow the numbered instructions, calling the listed mcp-atomictoolkit tools.
3. Use artifact download URLs returned by tools for file-based handoff.

All tools are available on the single FastMCP server (HTTP or STDIO). No separate venv/run launcher is required; calculators fall back automatically (kim → orb → nequix → EMT).

## Available Skills

- `general-atomictoolkit-setup`: Server startup, health check, capability listing.
- `mat-structure-workflow`: Build, import, manipulate, and analyze structures.
- `mat-md-analysis`: Relaxation, MD, trajectory analysis, diffusion, VACF.
- `fitting-analytical`: Fit LJ / Morse / Buckingham potentials and register them.
- `durable-jobs`: Submit, poll, and reconnect to long-running jobs with provenance.
- `dataset-generation`: Generate labeled structure datasets with provenance manifests.
- `end-to-end-recipe`: Full loop — generate data, fit, validate, run MD.

More skills can be added by adapting additional AtomisticSkills entries to use the tools in `src/mcp_atomictoolkit/mcp_server.py` and `workflows/`.

## Citation

If using the skills pattern, also cite:

Deng et al., *Harnessing AtomisticSkills for Agentic Atomistic Research*, arXiv:2605.24002 (2026).
