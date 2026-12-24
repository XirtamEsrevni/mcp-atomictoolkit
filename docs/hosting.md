# Hosting Atomic Toolkit MCP

A public MCP server needs a process that stays up and speaks Streamable HTTP. That rules out most "sleeps after 15 minutes" free web dynos unless you accept cold starts.

## What actually works on a free tier

**Best current option: Hugging Face Spaces (Docker).**

- Free CPU Space, public URL, port `7860` (this repo already uses that).
- Cold starts exist, but the Space stays associated with a stable URL clients can bookmark.
- Use the default `Dockerfile` in this repo (ASE + EMT + pymatgen only), or the pre-built slim image from GHCR.

Create a Space → SDK **Docker** → point it at this repository. Health check: `GET /healthz`. MCP endpoint: `POST /`. Server card: `GET /.well-known/mcp/server-card.json`.

**Render / Railway / Fly.io**

- Render no longer offers a useful always-on free Docker web service. `render.yaml` is kept for paid starter instances.
- Fly.io and Railway can host the lite image cheaply, but the true zero-dollar allowance is small and sleeps.
- Do not install `[full]` or `[mlip]` on a free VM. Orb/Nequix pull PyTorch and will OOM or time out the build.

## Image flavors

| File / Image | What you get | Use when |
| --- | --- | --- |
| `Dockerfile` / `ghcr.io/xirtamesrevni/mcp-atomictoolkit:latest` | ASE, pymatgen, FastMCP, EMT | Public free host |
| `Dockerfile.full` / `ghcr.io/xirtamesrevni/mcp-atomictoolkit:full` | + OpenKIM + Orb + Nequix | Paid box with ≥8 GB RAM |

Pre-built images are published to GHCR after every successful CI on `main`:

```bash
# slim (recommended)
docker pull ghcr.io/xirtamesrevni/mcp-atomictoolkit:latest
docker run --rm -p 7860:7860 ghcr.io/xirtamesrevni/mcp-atomictoolkit:latest

# full
docker pull ghcr.io/xirtamesrevni/mcp-atomictoolkit:full
docker run --rm -p 7860:7860 ghcr.io/xirtamesrevni/mcp-atomictoolkit:full
```

Build locally if preferred:

```bash
# lite, what users should hit
docker build -t mcp-atomictoolkit:lite .

# full MLIP stack
docker build -f Dockerfile.full -t mcp-atomictoolkit:full .
```

On the lite image, `calculator_name='auto'` falls through to EMT for Al/Cu/Ag/Au/Ni/Pd/Pt. Other chemistries need `[mlip]` or `[kim]`.

## Client config

```json
{
  "mcpServers": {
    "atomictoolkit": {
      "url": "https://YOUR-SPACE.hf.space/"
    }
  }
}
```

Keep MD `steps` and supercells small on free CPU. Prefer `relax_and_md_workflow` with `steps<=50` and EMT.


## Health check
`GET /healthz` reports status, version, tool count, active object store backend, Modal availability, auto compute backend, free-tier flag, and max MD steps.
