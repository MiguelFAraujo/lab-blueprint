#!/usr/bin/env python3
"""SebastianCom FieldOps 2.0 MCP server (local stdio transport, zero arbitrary shell)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

try:
    from mcp.server.mcpserver import MCPServer  # type: ignore  # noqa: E402
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer  # type: ignore  # noqa: E402

from fieldops_core import (  # noqa: E402
    WORKFLOWS,
    coverage,
    get_run_detail,
    inventory,
    recent_runs,
    run_workflow,
)
from fieldops.audit import list_audit_events  # noqa: E402
from fieldops.connectors import IdtOsClient, check_all_connectors  # noqa: E402
from fieldops.infra import check_infrastructure, list_infra_checks  # noqa: E402
from fieldops.reports import generate_report_html  # noqa: E402
from fieldops.scheduler import (  # noqa: E402
    collect_due_jobs,
    create_schedule,
    list_queue,
    list_schedules,
    process_queue,
    set_schedule_enabled,
)
from fieldops.service_desk import (  # noqa: E402
    create_order,
    list_devices,
    list_orders,
    register_device,
    update_order,
)

server = MCPServer("SebastianCom FieldOps")


@server.tool()
def inventory_tools() -> dict:
    """Detect candidate Kali tools installed on this host; read-only."""
    rows = inventory()
    installed = [r for r in rows if r["installed"]]
    return {
        "catalog_entries": len(rows),
        "installed_count": len(installed),
        "installed_tools": [
            {
                "id": r["id"],
                "binary": r["binary"],
                "category": r["category"],
                "quality_state": r["quality_state"],
                "adapter_status": r["adapter_status"],
            }
            for r in installed
        ],
    }


@server.tool()
def get_tool_coverage() -> dict:
    """Calculate evidence-backed functional coverage against the 40 percent gate."""
    data = coverage()
    return {
        k: data[k]
        for k in (
            "catalog_entries",
            "eligible_installed",
            "callable_adapters",
            "callable_percent",
            "validated_adapters",
            "required_validated_adapters",
            "coverage_percent",
            "gate",
        )
    }


@server.tool()
def list_workflows() -> list[dict]:
    """List fixed read-only workflows available in FieldOps."""
    return [
        {
            "id": key,
            "name": value["name"],
            "description": value["description"],
            "mode": value["mode"],
            "tool_count": len(value["commands"]),
        }
        for key, value in WORKFLOWS.items()
    ]


@server.tool()
def run_readonly_workflow(workflow_id: str, os_number: str = "") -> dict:
    """Run a predefined read-only workflow optionally linked to a service order."""
    return run_workflow(workflow_id, os_number=os_number, actor="mcp")


@server.tool()
def get_run_status(run_id: str) -> dict:
    """Get detailed execution status and step results for a run_id."""
    return get_run_detail(run_id)


@server.tool()
def recent_execution_history(limit: int = 10) -> list[dict]:
    """Get recent workflow execution metadata."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    return recent_runs(limit)


@server.tool()
def create_equipment(device_type: str, manufacturer: str, model: str, serial_ref: str = "", notes: str = "") -> dict:
    """Register a customer or lab equipment item (no personal files or CPF)."""
    return register_device(device_type, manufacturer, model, serial_ref=serial_ref, notes=notes, actor="mcp")


@server.tool()
def list_equipments() -> list[dict]:
    """List registered equipments."""
    return list_devices()


@server.tool()
def create_service_order(device_id: str, client_ref: str, reported_issue: str, client_consent: bool = False) -> dict:
    """Open a new service order linked to a registered equipment."""
    return create_order(device_id, client_ref, reported_issue, client_consent=client_consent, actor="mcp")


@server.tool()
def update_service_order(
    os_number: str,
    status: str | None = None,
    diagnosis: str | None = None,
    solution: str | None = None,
    parts_notes: str | None = None,
) -> dict:
    """Update status, diagnosis, solution or parts on an existing service order."""
    return update_order(
        os_number, status=status, diagnosis=diagnosis, solution=solution, parts_notes=parts_notes, actor="mcp"
    )


@server.tool()
def list_service_orders(status: str | None = None) -> list[dict]:
    """List service orders optionally filtered by status."""
    return list_orders(status=status)


@server.tool()
def schedule_workflow(
    workflow_id: str,
    recurrence: str = "interval",
    interval_minutes: int = 60,
    window_start: str = "00:00",
    window_end: str = "23:59",
) -> dict:
    """Create a persistent schedule for an authorized workflow_id."""
    return create_schedule(
        workflow_id, WORKFLOWS, recurrence=recurrence, interval_minutes=interval_minutes,
        window_start=window_start, window_end=window_end, actor="mcp"
    )


@server.tool()
def toggle_schedule(job_id: str, enabled: bool) -> dict:
    """Pause or resume a scheduled workflow job."""
    return set_schedule_enabled(job_id, enabled=enabled, actor="mcp")


@server.tool()
def list_automation_state() -> dict:
    """List all scheduled jobs and recent task queue items."""
    return {"schedules": list_schedules(), "queue": list_queue()}


@server.tool()
def run_scheduler_tick() -> dict:
    """Collect due jobs inside operating window and execute up to 1 queued task."""
    due = collect_due_jobs(WORKFLOWS)
    ran = process_queue(lambda wf, os_number="": run_workflow(wf, os_number=os_number, actor="scheduler"), max_tasks=1)
    return {"enqueued": len(due), "processed": ran}


@server.tool()
def get_report(run_id: str, os_number: str = "", conclusion: str = "") -> dict:
    """Generate and return path for an HTML technical report from a real run."""
    res = generate_report_html(run_id, os_number=os_number, conclusion=conclusion)
    return {"run_id": res["run_id"], "html_path": res["html_path"]}


@server.tool()
def check_lab_infrastructure() -> list[dict]:
    """Run real non-destructive checks for local station, Tailscale, and configured services."""
    return check_infrastructure(actor="mcp")


@server.tool()
def check_ecosystem_integrations() -> list[dict]:
    """Check IDT-OS, IDT Atendimento (minimized read-only), and n8n connector status."""
    return check_all_connectors()


@server.tool()
def list_idtos_orders(page: int = 0) -> dict:
    """List official service orders from IDT-OS REST API v1."""
    return IdtOsClient().list_os(page=page)


@server.tool()
def link_run_to_idtos(os_id: str, run_id: str, summary: str, dry_run: bool = True) -> dict:
    """Attach a FieldOps diagnostic run reference to an IDT-OS order (dry_run=True by default)."""
    return IdtOsClient().link_diagnostic_annotation(os_id, run_id, summary, dry_run=dry_run, actor="mcp")


@server.tool()
def get_audit_log(limit: int = 25) -> list[dict]:
    """Read immutable audit trail events."""
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    return list_audit_events(limit=limit)


if __name__ == "__main__":
    server.run(transport="stdio")
