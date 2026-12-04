"""Service Desk and Equipment management with data minimization."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fieldops.audit import record_audit
from fieldops.db import get_conn

VALID_OS_STATUSES = (
    "aberta",
    "em_diagnostico",
    "aguardando_aprovacao",
    "em_execucao",
    "concluida",
    "entregue",
)

_CPF_RE = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")


def _reject_sensitive(text: str, field_name: str) -> str:
    cleaned = (text or "").strip()
    if _CPF_RE.search(cleaned):
        raise ValueError(f"Política de privacidade: não informe CPF em {field_name}.")
    return cleaned


def register_device(
    device_type: str,
    manufacturer: str,
    model: str,
    serial_ref: str = "",
    notes: str = "",
    actor: str = "operator",
    db_path: Path | None = None,
) -> dict[str, Any]:
    dtype = _reject_sensitive(device_type, "device_type")
    mfg = _reject_sensitive(manufacturer, "manufacturer")
    mdl = _reject_sensitive(model, "model")
    if not dtype or not mfg or not mdl:
        raise ValueError("Tipo, fabricante e modelo são obrigatórios.")

    now = datetime.now(timezone.utc).isoformat()
    device_id = f"DEV-{uuid.uuid4().hex[:8].upper()}"
    with get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO devices (device_id, device_type, manufacturer, model, serial_ref, notes, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (device_id, dtype, mfg, mdl, _reject_sensitive(serial_ref, "serial_ref"), _reject_sensitive(notes, "notes"), now, now),
        )
    record_audit("device.create", "device", device_id, "OK", actor=actor, details={"model": f"{mfg} {mdl}"}, db_path=db_path)
    return get_device(device_id, db_path=db_path)


def get_device(device_id: str, db_path: Path | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM devices WHERE device_id = ?", (device_id,)).fetchone()
        if not row:
            raise ValueError(f"Equipamento não encontrado: {device_id}")
        orders = conn.execute(
            "SELECT os_number, status, reported_issue, created_at FROM service_orders WHERE device_id = ? ORDER BY created_at DESC",
            (device_id,),
        ).fetchall()
    item = dict(row)
    item["orders"] = [dict(o) for o in orders]
    return item


def list_devices(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM devices ORDER BY updated_at DESC").fetchall()
    return [dict(r) for r in rows]


def create_order(
    device_id: str,
    client_ref: str,
    reported_issue: str,
    client_consent: bool = False,
    actor: str = "operator",
    db_path: Path | None = None,
) -> dict[str, Any]:
    cref = _reject_sensitive(client_ref, "client_ref")
    issue = _reject_sensitive(reported_issue, "reported_issue")
    if not cref or not issue:
        raise ValueError("Referência do cliente e problema relatado são obrigatórios.")

    now = datetime.now(timezone.utc).isoformat()
    os_number = f"OS-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"
    with get_conn(db_path) as conn:
        dev = conn.execute("SELECT device_id FROM devices WHERE device_id = ?", (device_id,)).fetchone()
        if not dev:
            raise ValueError(f"Equipamento não encontrado: {device_id}")
        conn.execute(
            "INSERT INTO service_orders (os_number, device_id, client_ref, reported_issue, status, client_consent, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, 'aberta', ?, ?, ?)",
            (os_number, device_id, cref, issue, 1 if client_consent else 0, now, now),
        )
    record_audit(
        "order.create",
        "service_order",
        os_number,
        "OK",
        actor=actor,
        details={"device_id": device_id, "consent": bool(client_consent)},
        db_path=db_path,
    )
    return get_order(os_number, db_path=db_path)


def update_order(
    os_number: str,
    status: str | None = None,
    diagnosis: str | None = None,
    solution: str | None = None,
    parts_notes: str | None = None,
    last_run_id: str | None = None,
    client_consent: bool | None = None,
    actor: str = "operator",
    db_path: Path | None = None,
) -> dict[str, Any]:
    if status is not None and status not in VALID_OS_STATUSES:
        raise ValueError(f"Status inválido: {status}. Permitidos: {', '.join(VALID_OS_STATUSES)}")

    now = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM service_orders WHERE os_number = ?", (os_number,)).fetchone()
        if not row:
            raise ValueError(f"Ordem de serviço não encontrada: {os_number}")
        cur = dict(row)
        new_status = status if status is not None else cur["status"]
        closed_at = now if new_status in ("concluida", "entregue") and not cur["closed_at"] else cur["closed_at"]
        conn.execute(
            """
            UPDATE service_orders
            SET status = ?, diagnosis = ?, solution = ?, parts_notes = ?,
                last_run_id = ?, client_consent = ?, updated_at = ?, closed_at = ?
            WHERE os_number = ?
            """,
            (
                new_status,
                _reject_sensitive(diagnosis, "diagnosis") if diagnosis is not None else cur["diagnosis"],
                _reject_sensitive(solution, "solution") if solution is not None else cur["solution"],
                _reject_sensitive(parts_notes, "parts_notes") if parts_notes is not None else cur["parts_notes"],
                last_run_id if last_run_id is not None else cur["last_run_id"],
                (1 if client_consent else 0) if client_consent is not None else cur["client_consent"],
                now,
                closed_at,
                os_number,
            ),
        )
    event_name = "order.close" if status in ("concluida", "entregue") else "order.update"
    record_audit(event_name, "service_order", os_number, "OK", actor=actor, details={"status": new_status}, db_path=db_path)
    return get_order(os_number, db_path=db_path)


def get_order(os_number: str, db_path: Path | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        row = conn.execute(
            """
            SELECT o.*, d.device_type, d.manufacturer, d.model, d.serial_ref
            FROM service_orders o
            JOIN devices d ON o.device_id = d.device_id
            WHERE o.os_number = ?
            """,
            (os_number,),
        ).fetchone()
        if not row:
            raise ValueError(f"Ordem de serviço não encontrada: {os_number}")
        runs = conn.execute(
            "SELECT run_id, workflow_id, started_at, duration_seconds, status FROM runs WHERE os_number = ? ORDER BY started_at DESC",
            (os_number,),
        ).fetchall()
    item = dict(row)
    item["client_consent"] = bool(item["client_consent"])
    item["runs"] = [dict(r) for r in runs]
    return item


def list_orders(status: str | None = None, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        if status:
            rows = conn.execute(
                "SELECT o.*, d.device_type, d.manufacturer, d.model FROM service_orders o "
                "JOIN devices d ON o.device_id = d.device_id WHERE o.status = ? ORDER BY o.updated_at DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT o.*, d.device_type, d.manufacturer, d.model FROM service_orders o "
                "JOIN devices d ON o.device_id = d.device_id ORDER BY o.updated_at DESC",
            ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["client_consent"] = bool(item["client_consent"])
        out.append(item)
    return out
