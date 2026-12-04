"""Persistent Automation Hub: schedules, operating windows, duplicate-safe queue, and execution."""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from fieldops.audit import record_audit
from fieldops.db import get_conn

VALID_RECURRENCES = ("interval", "daily", "weekly")
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def _parse_hhmm(val: str) -> tuple[int, int]:
    m = _TIME_RE.match((val or "").strip())
    if not m:
        raise ValueError(f"Horário inválido '{val}'; esperado HH:MM (00:00-23:59).")
    return int(m.group(1)), int(m.group(2))


def in_operating_window(now_dt: datetime, window_start: str, window_end: str) -> bool:
    sh, sm = _parse_hhmm(window_start)
    eh, em = _parse_hhmm(window_end)
    cur_m = now_dt.hour * 60 + now_dt.minute
    start_m = sh * 60 + sm
    end_m = eh * 60 + em
    if start_m <= end_m:
        return start_m <= cur_m <= end_m
    return cur_m >= start_m or cur_m <= end_m


def _next_run_iso(base_dt: datetime, recurrence: str, interval_minutes: int) -> str:
    if recurrence == "daily":
        nxt = base_dt + timedelta(days=1)
    elif recurrence == "weekly":
        nxt = base_dt + timedelta(weeks=1)
    else:
        nxt = base_dt + timedelta(minutes=max(1, interval_minutes))
    return nxt.isoformat()


def create_schedule(
    workflow_id: str,
    allowed_workflows: set[str] | dict[str, Any],
    recurrence: str = "interval",
    interval_minutes: int = 60,
    window_start: str = "00:00",
    window_end: str = "23:59",
    start_immediately: bool = False,
    actor: str = "operator",
    db_path: Path | None = None,
) -> dict[str, Any]:
    if workflow_id not in allowed_workflows:
        raise ValueError(f"Workflow não autorizado: {workflow_id}")
    if recurrence not in VALID_RECURRENCES:
        raise ValueError(f"Recorrência inválida: {recurrence}")
    if interval_minutes < 1:
        raise ValueError("interval_minutes deve ser >= 1")
    _parse_hhmm(window_start)
    _parse_hhmm(window_end)

    now = datetime.now(timezone.utc)
    next_run = now.isoformat() if start_immediately else _next_run_iso(now, recurrence, interval_minutes)
    job_id = f"JOB-{uuid.uuid4().hex[:8].upper()}"
    with get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO scheduled_jobs (job_id, workflow_id, recurrence, interval_minutes, window_start, window_end, enabled, next_run_at, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)",
            (job_id, workflow_id, recurrence, int(interval_minutes), window_start, window_end, next_run, now.isoformat()),
        )
    record_audit("schedule.create", "scheduled_job", job_id, "OK", actor=actor, details={"workflow_id": workflow_id, "recurrence": recurrence}, db_path=db_path)
    return get_schedule(job_id, db_path=db_path)


def get_schedule(job_id: str, db_path: Path | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM scheduled_jobs WHERE job_id = ?", (job_id,)).fetchone()
        if not row:
            raise ValueError(f"Agendamento não encontrado: {job_id}")
    item = dict(row)
    item["enabled"] = bool(item["enabled"])
    return item


def list_schedules(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM scheduled_jobs ORDER BY created_at DESC").fetchall()
    out = []
    for r in rows:
        item = dict(r)
        item["enabled"] = bool(item["enabled"])
        out.append(item)
    return out


def set_schedule_enabled(job_id: str, enabled: bool, actor: str = "operator", db_path: Path | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT job_id FROM scheduled_jobs WHERE job_id = ?", (job_id,)).fetchone()
        if not row:
            raise ValueError(f"Agendamento não encontrado: {job_id}")
        conn.execute("UPDATE scheduled_jobs SET enabled = ? WHERE job_id = ?", (1 if enabled else 0, job_id))
    record_audit("schedule.resume" if enabled else "schedule.pause", "scheduled_job", job_id, "OK", actor=actor, db_path=db_path)
    return get_schedule(job_id, db_path=db_path)


def delete_schedule(job_id: str, actor: str = "operator", db_path: Path | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        cur = conn.execute("DELETE FROM scheduled_jobs WHERE job_id = ?", (job_id,))
        if cur.rowcount == 0:
            raise ValueError(f"Agendamento não encontrado: {job_id}")
    record_audit("schedule.delete", "scheduled_job", job_id, "OK", actor=actor, db_path=db_path)
    return {"deleted": job_id}


def enqueue_workflow(
    workflow_id: str,
    allowed_workflows: set[str] | dict[str, Any],
    job_id: str = "",
    os_number: str = "",
    actor: str = "scheduler",
    db_path: Path | None = None,
) -> dict[str, Any] | None:
    if workflow_id not in allowed_workflows:
        raise ValueError(f"Workflow não autorizado: {workflow_id}")

    now = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        dup = conn.execute(
            "SELECT task_id FROM task_queue WHERE workflow_id = ? AND status IN ('queued', 'running') LIMIT 1",
            (workflow_id,),
        ).fetchone()
        if dup:
            return None
        task_id = f"TSK-{uuid.uuid4().hex[:8].upper()}"
        conn.execute(
            "INSERT INTO task_queue (task_id, job_id, workflow_id, os_number, status, attempts, created_at) "
            "VALUES (?, ?, ?, ?, 'queued', 0, ?)",
            (task_id, job_id, workflow_id, os_number, now),
        )
    record_audit("queue.enqueue", "task_queue", task_id, "OK", actor=actor, details={"workflow_id": workflow_id, "job_id": job_id}, db_path=db_path)
    return get_task(task_id, db_path=db_path)


def get_task(task_id: str, db_path: Path | None = None) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM task_queue WHERE task_id = ?", (task_id,)).fetchone()
        if not row:
            raise ValueError(f"Tarefa não encontrada: {task_id}")
    return dict(row)


def list_queue(limit: int = 30, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM task_queue ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def cancel_task(task_id: str, actor: str = "operator", db_path: Path | None = None) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT status FROM task_queue WHERE task_id = ?", (task_id,)).fetchone()
        if not row:
            raise ValueError(f"Tarefa não encontrada: {task_id}")
        if row["status"] != "queued":
            raise ValueError(f"Não é possível cancelar tarefa no estado '{row['status']}'.")
        conn.execute("UPDATE task_queue SET status = 'cancelled', finished_at = ? WHERE task_id = ?", (now, task_id))
    record_audit("queue.cancel", "task_queue", task_id, "OK", actor=actor, db_path=db_path)
    return get_task(task_id, db_path=db_path)


def collect_due_jobs(
    allowed_workflows: set[str] | dict[str, Any],
    now_dt: datetime | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    now = now_dt or datetime.now(timezone.utc)
    enqueued: list[dict[str, Any]] = []
    for job in list_schedules(db_path=db_path):
        if not job["enabled"]:
            continue
        if not in_operating_window(now, job["window_start"], job["window_end"]):
            continue
        due_at = datetime.fromisoformat(job["next_run_at"])
        if due_at <= now:
            task = enqueue_workflow(job["workflow_id"], allowed_workflows, job_id=job["job_id"], db_path=db_path)
            nxt = _next_run_iso(now, job["recurrence"], job["interval_minutes"])
            with get_conn(db_path) as conn:
                conn.execute("UPDATE scheduled_jobs SET next_run_at = ? WHERE job_id = ?", (nxt, job["job_id"]))
            if task:
                enqueued.append(task)
    return enqueued


def process_queue(
    runner_fn: Callable[..., dict[str, Any]],
    max_tasks: int = 1,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Process queued tasks with concurrency=1 lock."""
    processed: list[dict[str, Any]] = []
    with get_conn(db_path) as conn:
        running = conn.execute("SELECT task_id FROM task_queue WHERE status = 'running' LIMIT 1").fetchone()
        if running:
            return []

    for _ in range(max_tasks):
        with get_conn(db_path) as conn:
            row = conn.execute("SELECT * FROM task_queue WHERE status = 'queued' ORDER BY created_at ASC LIMIT 1").fetchone()
            if not row:
                break
            task = dict(row)
            started_at = datetime.now(timezone.utc).isoformat()
            conn.execute(
                "UPDATE task_queue SET status = 'running', attempts = attempts + 1, started_at = ? WHERE task_id = ?",
                (started_at, task["task_id"]),
            )

        try:
            res = runner_fn(task["workflow_id"], os_number=task["os_number"])
            finished_at = datetime.now(timezone.utc).isoformat()
            status = "completed" if res.get("status") in {"OK", "ATTENTION"} else "failed"
            run_id = res.get("run_id", "")
            err = ""
        except Exception as exc:
            finished_at = datetime.now(timezone.utc).isoformat()
            status = "failed"
            run_id = ""
            err = str(exc)

        with get_conn(db_path) as conn:
            conn.execute(
                "UPDATE task_queue SET status = ?, error = ?, run_id = ?, finished_at = ? WHERE task_id = ?",
                (status, err, run_id, finished_at, task["task_id"]),
            )
            if task["job_id"]:
                if status == "failed":
                    conn.execute(
                        "UPDATE scheduled_jobs SET last_run_at = ?, last_status = 'FAILED', failure_count = failure_count + 1 WHERE job_id = ?",
                        (finished_at, task["job_id"]),
                    )
                else:
                    conn.execute(
                        "UPDATE scheduled_jobs SET last_run_at = ?, last_status = ? WHERE job_id = ?",
                        (finished_at, status.upper(), task["job_id"]),
                    )

        record_audit(
            "queue.execute",
            "task_queue",
            task["task_id"],
            "OK" if status == "completed" else "FAILED",
            actor="scheduler",
            details={"workflow_id": task["workflow_id"], "run_id": run_id, "error": err},
            db_path=db_path,
        )
        processed.append(get_task(task["task_id"], db_path=db_path))
    return processed
