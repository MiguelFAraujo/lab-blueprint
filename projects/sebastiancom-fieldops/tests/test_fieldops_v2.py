"""Comprehensive test suite for SebastianCom FieldOps 2.0."""
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pytest

import fieldops_core
from fieldops.audit import list_audit_events
from fieldops.db import ensure_db, get_conn
from fieldops.infra import check_infrastructure
from fieldops.reports import generate_report_html
from fieldops.scheduler import (
    cancel_task,
    collect_due_jobs,
    create_schedule,
    delete_schedule,
    enqueue_workflow,
    in_operating_window,
    list_queue,
    list_schedules,
    process_queue,
    set_schedule_enabled,
)
from fieldops.service_desk import create_order, get_device, get_order, list_orders, register_device, update_order
from fieldops.web import create_server


def test_db_migrations_are_idempotent(tmp_path: Path):
    db = tmp_path / "fieldops.sqlite3"
    ensure_db(db)
    ensure_db(db)
    with get_conn(db) as conn:
        versions = [r[0] for r in conn.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()]
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    assert versions == [1, 2, 3, 4]
    assert {"runs", "adapter_runs", "devices", "service_orders", "scheduled_jobs", "task_queue", "audit_events", "infra_checks", "app_settings"}.issubset(tables)


def test_service_desk_equipment_order_lifecycle_and_privacy(tmp_path: Path):
    db = tmp_path / "sd.sqlite3"
    dev = register_device("Notebook", "Dell", "Latitude 5420", serial_ref="TAG-01", db_path=db)
    assert dev["device_id"].startswith("DEV-")

    with pytest.raises(ValueError, match="CPF"):
        create_order(dev["device_id"], "123.456.789-00", "Não liga", db_path=db)

    os_obj = create_order(dev["device_id"], "Cliente-Bench-01", "Lentidão no boot", client_consent=True, db_path=db)
    assert os_obj["status"] == "aberta"
    assert os_obj["client_consent"] is True

    updated = update_order(os_obj["os_number"], status="em_diagnostico", diagnosis="SMART verificado", db_path=db)
    assert updated["status"] == "em_diagnostico"

    closed = update_order(os_obj["os_number"], status="concluida", solution="Limpeza e ajuste", db_path=db)
    assert closed["status"] == "concluida"
    assert closed["closed_at"]

    assert len(list_orders(status="concluida", db_path=db)) == 1
    assert len(get_device(dev["device_id"], db_path=db)["orders"]) == 1

    events = list_audit_events(db_path=db)
    assert any(e["event_type"] == "order.close" and e["target_id"] == os_obj["os_number"] for e in events)


def test_scheduler_persistence_window_dedup_pause_and_failure(tmp_path: Path):
    db = tmp_path / "sched.sqlite3"
    ensure_db(db)

    with pytest.raises(ValueError):
        create_schedule("rm -rf /", fieldops_core.WORKFLOWS, db_path=db)

    job = create_schedule(
        "hardware_quick",
        fieldops_core.WORKFLOWS,
        recurrence="interval",
        interval_minutes=30,
        window_start="08:00",
        window_end="22:00",
        start_immediately=True,
        db_path=db,
    )
    assert len(list_schedules(db_path=db)) == 1

    # Outside window -> nothing enqueued
    outside = datetime(2026, 12, 4, 3, 0, tzinfo=timezone.utc)
    assert in_operating_window(outside, "08:00", "22:00") is False
    assert collect_due_jobs(fieldops_core.WORKFLOWS, now_dt=outside, db_path=db) == []

    # Pause -> nothing enqueued even inside window
    set_schedule_enabled(job["job_id"], False, db_path=db)
    inside = datetime.now(timezone.utc).replace(hour=21, minute=0, second=0, microsecond=0)
    if inside < datetime.fromisoformat(job["next_run_at"]):
        from datetime import timedelta
        inside = datetime.fromisoformat(job["next_run_at"]) + timedelta(minutes=1)
        inside = inside.replace(hour=21)
    assert collect_due_jobs(fieldops_core.WORKFLOWS, now_dt=inside, db_path=db) == []

    # Resume -> enqueued once; duplicate enqueue rejected
    set_schedule_enabled(job["job_id"], True, db_path=db)
    due = collect_due_jobs(fieldops_core.WORKFLOWS, now_dt=inside, db_path=db)
    assert len(due) == 1
    assert enqueue_workflow("hardware_quick", fieldops_core.WORKFLOWS, db_path=db) is None

    # Cancel and re-enqueue to test failure handling
    cancelled = cancel_task(due[0]["task_id"], db_path=db)
    assert cancelled["status"] == "cancelled"

    t2 = enqueue_workflow("hardware_quick", fieldops_core.WORKFLOWS, job_id=job["job_id"], db_path=db)
    assert t2 is not None

    def failing_runner(_wf: str, os_number: str = ""):
        raise RuntimeError("simulated executor failure")

    ran = process_queue(failing_runner, max_tasks=1, db_path=db)
    assert len(ran) == 1
    assert ran[0]["status"] == "failed"
    assert "simulated executor failure" in ran[0]["error"]
    assert list_schedules(db_path=db)[0]["failure_count"] == 1

    delete_schedule(job["job_id"], db_path=db)
    assert list_schedules(db_path=db) == []


def test_infra_check_never_fabricates_remote_nodes(tmp_path: Path, monkeypatch):
    db = tmp_path / "infra.sqlite3"
    for var in ("FIELDOPS_RPI_HOST", "FIELDOPS_OPI_HOST", "FIELDOPS_N8N_URL", "FIELDOPS_KUMA_URL", "FIELDOPS_NETDATA_URL", "FIELDOPS_DASHY_URL"):
        monkeypatch.delenv(var, raising=False)
    nodes = check_infrastructure(db_path=db)
    by_id = {n["node_id"]: n for n in nodes}
    assert by_id["kali-station"]["status"] == "ONLINE"
    assert by_id["raspberry-pi"]["status"] == "NOT_CONFIGURED"
    assert by_id["orange-pi"]["status"] == "NOT_CONFIGURED"


def test_end_to_end_http_api_and_report_generation(tmp_path: Path, monkeypatch):
    db = tmp_path / "e2e.sqlite3"
    reports_dir = tmp_path / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(fieldops_core, "DB_PATH", db)
    monkeypatch.setattr(fieldops_core, "ROOT", tmp_path)
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config" / "tool-catalog.json").write_text("[]", encoding="utf-8")

    server = create_server("127.0.0.1", 0)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        def req(path: str, method: str = "GET", body: dict | None = None):
            data = json.dumps(body).encode() if body is not None else None
            r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method=method, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, resp.read().decode("utf-8")

        st, html_home = req("/")
        assert st == 200
        assert "IDT FieldOps" in html_home

        # Device -> Order -> Run workflow -> Report
        st, dev_raw = req("/api/devices", "POST", {"device_type": "Notebook", "manufacturer": "Acer", "model": "Aspire"})
        assert st == 201
        dev = json.loads(dev_raw)

        st, os_raw = req("/api/orders", "POST", {"device_id": dev["device_id"], "client_ref": "OS-Test", "reported_issue": "Checkup", "client_consent": True})
        assert st == 201
        os_obj = json.loads(os_raw)

        st, run_raw = req("/api/workflows/run", "POST", {"workflow_id": "hardware_quick", "os_number": os_obj["os_number"]})
        assert st == 200
        run = json.loads(run_raw)
        assert run["run_id"]

        st, rep_raw = req("/api/reports/generate", "POST", {"run_id": run["run_id"], "os_number": os_obj["os_number"], "conclusion": "Equipamento íntegro."})
        assert st == 200
        rep = json.loads(rep_raw)
        st, rep_html = req(rep["url"])
        assert st == 200
        assert os_obj["os_number"] in rep_html
        assert "Equipamento íntegro." in rep_html

        # Arbitrary workflow must fail with 400
        with pytest.raises(urllib.error.HTTPError) as err:
            req("/api/workflows/run", "POST", {"workflow_id": "arbitrary-shell"})
        assert err.value.code == 400

        # Theme setting persistence
        st, settings_raw = req("/api/settings", "POST", {"key": "theme", "value": "light"})
        assert st == 200
        assert json.loads(settings_raw)["theme"] == "light"
    finally:
        server.shutdown()
        server.server_close()


def test_mcp_server_tools_registered():
    pytest.importorskip("mcp")
    import fieldops_mcp

    names = set(fieldops_mcp.server._tool_manager._tools.keys())
    expected = {
        "inventory_tools",
        "get_tool_coverage",
        "list_workflows",
        "run_readonly_workflow",
        "get_run_status",
        "recent_execution_history",
        "create_equipment",
        "list_equipments",
        "create_service_order",
        "update_service_order",
        "list_service_orders",
        "schedule_workflow",
        "toggle_schedule",
        "list_automation_state",
        "run_scheduler_tick",
        "get_report",
        "check_lab_infrastructure",
        "check_ecosystem_integrations",
        "list_idtos_orders",
        "link_run_to_idtos",
        "get_audit_log",
    }
    assert expected.issubset(names)


def test_access_control_token_and_cookie(tmp_path: Path, monkeypatch):
    db = tmp_path / "auth.sqlite3"
    monkeypatch.setattr(fieldops_core, "DB_PATH", db)
    monkeypatch.setattr(fieldops_core, "ROOT", tmp_path)
    (tmp_path / "config").mkdir(parents=True, exist_ok=True)
    (tmp_path / "config" / "tool-catalog.json").write_text("[]", encoding="utf-8")

    server = create_server("127.0.0.1", 0, access_token="secret-test-token")
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    try:
        # Unauthenticated GET / shows login screen
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
            assert resp.status == 200
            assert "Acesso Autenticado" in resp.read().decode("utf-8")

        # Unauthenticated API call returns 401
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/overview", timeout=5)
        assert err.value.code == 401

        # Wrong token on login returns 401 and logs auth.denied
        bad_req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/auth/login",
            data=b'{"token":"wrong"}',
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with pytest.raises(urllib.error.HTTPError) as err2:
            urllib.request.urlopen(bad_req, timeout=5)
        assert err2.value.code == 401

        # Bearer token works
        ok_req = urllib.request.Request(
            f"http://127.0.0.1:{port}/api/overview",
            headers={"Authorization": "Bearer secret-test-token"},
        )
        with urllib.request.urlopen(ok_req, timeout=5) as resp:
            assert resp.status == 200
            assert json.loads(resp.read().decode("utf-8"))["auth_enabled"] is True

        events = list_audit_events(db_path=db)
        assert any(e["event_type"] == "auth.denied" for e in events)
    finally:
        server.shutdown()
        server.server_close()


def test_cli_status_and_workflows(capsys):
    import fieldops_cli

    assert fieldops_cli.main(["status"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["platform"] == "IDT FieldOps"

    assert fieldops_cli.main(["workflows"]) == 0
    wfs = json.loads(capsys.readouterr().out)
    assert len(wfs) >= 9

