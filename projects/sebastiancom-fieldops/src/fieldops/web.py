"""FieldOps 2.0 HTTP REST API and web server (loopback-bound, modular, zero fake controls)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import fieldops_core  # noqa: E402
from fieldops.audit import list_audit_events, record_audit  # noqa: E402
from fieldops.connectors import IdtOsClient, check_all_connectors  # noqa: E402
from fieldops.db import get_conn  # noqa: E402
from fieldops.infra import check_infrastructure, list_infra_checks  # noqa: E402
from fieldops.reports import generate_report_html  # noqa: E402
from fieldops.scheduler import (  # noqa: E402
    cancel_task,
    collect_due_jobs,
    create_schedule,
    delete_schedule,
    enqueue_workflow,
    list_queue,
    list_schedules,
    process_queue,
    set_schedule_enabled,
)
from fieldops.service_desk import (  # noqa: E402
    create_order,
    get_device,
    get_order,
    list_devices,
    list_orders,
    register_device,
    update_order,
)
from fieldops.ui import render_app_html  # noqa: E402
from validate_adapters import validate_all_adapters  # noqa: E402


def _get_settings(db_path: Path | None = None) -> dict[str, str]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
    return {r["key"]: r["value"] for r in rows}


def _set_setting(key: str, value: str, db_path: Path | None = None) -> dict[str, str]:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO app_settings (key, value, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, value, now),
        )
    record_audit("setting.update", "setting", key, "OK", details={"value": value}, db_path=db_path)
    return _get_settings(db_path)


def build_overview_payload() -> dict[str, Any]:
    db_path = fieldops_core.DB_PATH
    cov = fieldops_core.coverage()
    runs = fieldops_core.recent_runs(25)
    orders = list_orders(db_path=db_path)
    open_orders = [o for o in orders if o["status"] not in ("concluida", "entregue")]
    schedules = list_schedules(db_path=db_path)
    queue = list_queue(limit=30, db_path=db_path)
    infra = list_infra_checks(db_path=db_path)
    alerts = [r for r in runs if r["status"] != "OK"]
    return {
        "coverage": cov,
        "workflows": [
            {
                "id": k,
                "name": v["name"],
                "description": v["description"],
                "mode": v["mode"],
                "risk": "Baixo (somente leitura)",
                "timeout_per_step_s": 20,
                "tools": [cmd[0] for cmd in v["commands"]],
                "tool_count": len(v["commands"]),
            }
            for k, v in fieldops_core.WORKFLOWS.items()
        ],
        "recent_runs": runs,
        "recent_adapters": fieldops_core.recent_adapter_runs(30),
        "devices": list_devices(db_path=db_path),
        "orders": orders,
        "open_orders_count": len(open_orders),
        "schedules": schedules,
        "enabled_schedules_count": sum(1 for s in schedules if s["enabled"]),
        "queue": queue,
        "running_count": sum(1 for q in queue if q["status"] == "running"),
        "infra": infra,
        "audit": list_audit_events(limit=50, db_path=db_path),
        "alerts": alerts,
        "settings": _get_settings(db_path=db_path),
        "reports_list": sorted(
            [p.name for p in (fieldops_core.ROOT / "reports").glob("*.html")],
            reverse=True,
        ),
    }


class FieldOpsHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, code: int, text: str) -> None:
        body = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw.strip() else {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        db_path = fieldops_core.DB_PATH

        try:
            if path == "/":
                self._send_html(200, render_app_html())
            elif path == "/api/overview":
                self._send_json(200, build_overview_payload())
            elif path.startswith("/api/runs/"):
                run_id = path.split("/api/runs/", 1)[1].strip("/")
                self._send_json(200, fieldops_core.get_run_detail(run_id))
            elif path.startswith("/api/orders/"):
                os_num = path.split("/api/orders/", 1)[1].strip("/")
                self._send_json(200, get_order(os_num, db_path=db_path))
            elif path.startswith("/api/devices/"):
                dev_id = path.split("/api/devices/", 1)[1].strip("/")
                self._send_json(200, get_device(dev_id, db_path=db_path))
            elif path.startswith("/reports/") and path.endswith(".html"):
                fname = Path(path).name
                fpath = fieldops_core.ROOT / "reports" / fname
                if not fpath.exists():
                    self._send_json(404, {"error": "report_not_found"})
                else:
                    self._send_html(200, fpath.read_text(encoding="utf-8"))
            else:
                self._send_json(404, {"error": "not_found"})
        except ValueError as exc:
            self._send_json(404, {"error": str(exc)})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        db_path = fieldops_core.DB_PATH
        try:
            data = self._read_json()
            if path == "/api/workflows/run":
                wf_id = str(data.get("workflow_id", ""))
                os_num = str(data.get("os_number", ""))
                res = fieldops_core.run_workflow(wf_id, os_number=os_num, actor="web-ui")
                self._send_json(200, res)
            elif path == "/api/devices":
                dev = register_device(
                    str(data.get("device_type", "")),
                    str(data.get("manufacturer", "")),
                    str(data.get("model", "")),
                    serial_ref=str(data.get("serial_ref", "")),
                    notes=str(data.get("notes", "")),
                    actor="web-ui",
                    db_path=db_path,
                )
                self._send_json(201, dev)
            elif path == "/api/orders":
                order = create_order(
                    str(data.get("device_id", "")),
                    str(data.get("client_ref", "")),
                    str(data.get("reported_issue", "")),
                    client_consent=bool(data.get("client_consent", False)),
                    actor="web-ui",
                    db_path=db_path,
                )
                self._send_json(201, order)
            elif path == "/api/orders/update":
                order = update_order(
                    str(data.get("os_number", "")),
                    status=data.get("status"),
                    diagnosis=data.get("diagnosis"),
                    solution=data.get("solution"),
                    parts_notes=data.get("parts_notes"),
                    client_consent=data.get("client_consent"),
                    actor="web-ui",
                    db_path=db_path,
                )
                self._send_json(200, order)
            elif path == "/api/schedules":
                job = create_schedule(
                    str(data.get("workflow_id", "")),
                    fieldops_core.WORKFLOWS,
                    recurrence=str(data.get("recurrence", "interval")),
                    interval_minutes=int(data.get("interval_minutes", 60)),
                    window_start=str(data.get("window_start", "00:00")),
                    window_end=str(data.get("window_end", "23:59")),
                    start_immediately=bool(data.get("start_immediately", False)),
                    actor="web-ui",
                    db_path=db_path,
                )
                self._send_json(201, job)
            elif path == "/api/schedules/toggle":
                job = set_schedule_enabled(
                    str(data.get("job_id", "")),
                    enabled=bool(data.get("enabled", True)),
                    actor="web-ui",
                    db_path=db_path,
                )
                self._send_json(200, job)
            elif path == "/api/schedules/delete":
                res = delete_schedule(str(data.get("job_id", "")), actor="web-ui", db_path=db_path)
                self._send_json(200, res)
            elif path == "/api/scheduler/tick":
                due = collect_due_jobs(fieldops_core.WORKFLOWS, db_path=db_path)
                ran = process_queue(
                    lambda wf, os_number="": fieldops_core.run_workflow(wf, os_number=os_number, actor="scheduler"),
                    max_tasks=2,
                    db_path=db_path,
                )
                self._send_json(200, {"enqueued": len(due), "processed": ran})
            elif path == "/api/queue/enqueue":
                tsk = enqueue_workflow(
                    str(data.get("workflow_id", "")),
                    fieldops_core.WORKFLOWS,
                    os_number=str(data.get("os_number", "")),
                    actor="web-ui",
                    db_path=db_path,
                )
                self._send_json(200, {"task": tsk, "deduplicated": tsk is None})
            elif path == "/api/queue/cancel":
                tsk = cancel_task(str(data.get("task_id", "")), actor="web-ui", db_path=db_path)
                self._send_json(200, tsk)
            elif path == "/api/tools/audit":
                summary = validate_all_adapters()
                self._send_json(200, summary)
            elif path == "/api/infra/check":
                res = check_infrastructure(actor="web-ui", db_path=db_path)
                self._send_json(200, {"nodes": res})
            elif path == "/api/integrations/check":
                self._send_json(200, {"connectors": check_all_connectors()})
            elif path == "/api/integrations/idtos/annotate":
                res = IdtOsClient().link_diagnostic_annotation(
                    data.get("os_id", ""),
                    str(data.get("run_id", "")),
                    str(data.get("summary", "")),
                    dry_run=bool(data.get("dry_run", True)),
                    actor="web-ui",
                    db_path=db_path,
                )
                self._send_json(200, res)
            elif path == "/api/reports/generate":
                res = generate_report_html(
                    str(data.get("run_id", "")),
                    os_number=str(data.get("os_number", "")),
                    conclusion=str(data.get("conclusion", "")),
                    output_dir=fieldops_core.ROOT / "reports",
                    db_path=db_path,
                )
                self._send_json(200, {"run_id": res["run_id"], "url": f"/reports/{res['run_id']}.html"})
            elif path == "/api/settings":
                key = str(data.get("key", ""))
                val = str(data.get("value", ""))
                if not key:
                    raise ValueError("key obrigatória")
                self._send_json(200, _set_setting(key, val, db_path=db_path))
            else:
                self._send_json(404, {"error": "not_found"})
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})

    def log_message(self, fmt: str, *args: Any) -> None:
        print("[FieldOps 2.0 HTTP] " + fmt % args)


def create_server(host: str = "127.0.0.1", port: int = 8787) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), FieldOpsHandler)
