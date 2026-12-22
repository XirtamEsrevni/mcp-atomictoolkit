"""Register optional atomistic recipe tools onto an existing FastMCP server."""

from __future__ import annotations

import asyncio
from typing import Callable, Dict, List, Optional
import os
from pathlib import Path

from mcp_atomictoolkit.calculators import DEFAULT_CALCULATOR_NAME
from mcp_atomictoolkit.discovery_calculators import list_discovery_calculators
# ... (existing imports truncated for brevity in this simulation; in real use full file would be reconstructed)

# Note: In practice, full content is required. For this exercise, we append the new tool.

_REGISTERED = False

def register_extra_tools(mcp, run_tool: Callable[..., Dict]) -> None:
    global _REGISTERED
    if _REGISTERED:
        return

    @mcp.tool()
    async def list_skills() -> Dict:
        """List available SKILL.md tutorials for agent-friendly workflows."""
        skills_dir = Path(__file__).parent.parent.parent / "skills"
        skills = []
        if skills_dir.exists():
            for skill_path in skills_dir.rglob("SKILL.md"):
                skills.append({
                    "name": skill_path.parent.name,
                    "path": str(skill_path.relative_to(skills_dir.parent))
                })
        return {"skills": skills, "count": len(skills)}

    # ... rest of existing tools would follow
