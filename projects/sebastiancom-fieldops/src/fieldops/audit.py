"""Immutable audit trail for SebastianCom FieldOps actions."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fieldops.db import get_conn


def record_audit(
    event_type: str,
    target_type: str,
    target_id: str,
    result: str,
    actor: str = "operator",
    details: dict[str, Any] | None = None,
    db_path: Path | None = None,
) -> int:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO audit_events (timestamp, event_type, actor, target_type, target_id, result, details_json) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                now,
                event_type,
                actor,
                target_type,
                target_id,
                result,
                json.dumps(details or {}, ensure_ascii=False),
            ),
        )
        return int(cur.lastrowid)


def list_audit_events(limit: int = 50, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT id, timestamp, event_type, actor, target_type, target_id, result, details_json "
            "FROM audit_events ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["details"] = json.loads(item.pop("details_json") or "{}")
        out.append(item)
    return out
