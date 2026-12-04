#!/usr/bin/env python3
"""SebastianCom FieldOps MCP server (local stdio transport)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mcp.server.fastmcp import FastMCP  # noqa: E402
from fieldops_core import coverage, inventory, recent_runs, run_workflow, WORKFLOWS  # noqa: E402

server = FastMCP("SebastianCom FieldOps")


@server.tool()
def inventory_tools() -> dict:
    """Detect candidate Kali tools installed on this host; read-only."""
    rows = inventory()
    installed = [r for r in rows if r["installed"]]
    return {
        "catalog_entries": len(rows),
        "installed_count": len(installed),
        "installed_tools": [
            {"id": r["id"], "binary": r["binary"], "category": r["category"],
             "adapter_status": r["adapter_status"]}
            for r in installed
        ],
    }


@server.tool()
def get_tool_coverage() -> dict:
    """Calculate evidence-backed coverage against the 40 percent gate."""
    data = coverage()
    return {k: data[k] for k in (
        "catalog_entries", "eligible_installed", "validated_adapters",
        "required_validated_adapters", "coverage_percent", "gate"
    )}


@server.tool()
def list_workflows() -> list[dict]:
    """List fixed read-only workflows available in the first milestone."""
    return [
        {"id": key, "name": value["name"], "description": value["description"],
         "mode": value["mode"]}
        for key, value in WORKFLOWS.items()
    ]


@server.tool()
def run_readonly_workflow(workflow_id: str) -> dict:
    """Run a predefined read-only workflow; arbitrary shell commands are forbidden."""
    return run_workflow(workflow_id)


@server.tool()
def recent_execution_history(limit: int = 10) -> list[dict]:
    """Get recent execution metadata without returning raw diagnostic output."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    return recent_runs(limit)


if __name__ == "__main__":
    server.run(transport="stdio")
