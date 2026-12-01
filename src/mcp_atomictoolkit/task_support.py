"""Optional FastMCP task helpers. Not available on FastMCP 4.x.

The server uses its own disk-backed JobStore for long-running work.
"""
from __future__ import annotations

def _unavailable(*args, **kwargs):
    raise RuntimeError(
        "FastMCP tasks are not available on FastMCP 4.x. "
        "Use submit_*_job / get_job for background work."
    )

# Re-export stubs so imports do not fail at collection time.
class TaskConfig:  # noqa: N801
    def __init__(self, *args, **kwargs):
        pass

build_task_key = _unavailable
parse_task_key = _unavailable
