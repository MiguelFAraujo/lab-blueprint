"""SQLite persistence and versioned schema migrations for SebastianCom FieldOps."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = ROOT / "data" / "fieldops.sqlite3"


def _m001_core_tables(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            run_id TEXT PRIMARY KEY,
            workflow_id TEXT NOT NULL,
            started_at TEXT NOT NULL,
            duration_seconds REAL NOT NULL,
            status TEXT NOT NULL,
            result_json TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS adapter_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tool_id TEXT NOT NULL,
            quality_state TEXT NOT NULL,
            workflow_id TEXT NOT NULL,
            executed_at TEXT NOT NULL,
            duration_seconds REAL NOT NULL,
            evidence_ref TEXT NOT NULL,
            parsed_json TEXT NOT NULL,
            error TEXT NOT NULL
        )
    """)


def _m002_service_desk_and_audit(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            device_id TEXT PRIMARY KEY,
            device_type TEXT NOT NULL,
            manufacturer TEXT NOT NULL,
            model TEXT NOT NULL,
            serial_ref TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS service_orders (
            os_number TEXT PRIMARY KEY,
            device_id TEXT NOT NULL,
            client_ref TEXT NOT NULL,
            reported_issue TEXT NOT NULL,
            diagnosis TEXT NOT NULL DEFAULT '',
            solution TEXT NOT NULL DEFAULT '',
            parts_notes TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'aberta',
            client_consent INTEGER NOT NULL DEFAULT 0,
            last_run_id TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            closed_at TEXT NOT NULL DEFAULT '',
            FOREIGN KEY (device_id) REFERENCES devices(device_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            event_type TEXT NOT NULL,
            actor TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT NOT NULL,
            result TEXT NOT NULL,
            details_json TEXT NOT NULL
        )
    """)


def _m003_automation_infra_settings(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS scheduled_jobs (
            job_id TEXT PRIMARY KEY,
            workflow_id TEXT NOT NULL,
            recurrence TEXT NOT NULL,
            interval_minutes INTEGER NOT NULL DEFAULT 60,
            window_start TEXT NOT NULL DEFAULT '00:00',
            window_end TEXT NOT NULL DEFAULT '23:59',
            enabled INTEGER NOT NULL DEFAULT 1,
            next_run_at TEXT NOT NULL,
            last_run_at TEXT NOT NULL DEFAULT '',
            last_status TEXT NOT NULL DEFAULT 'PENDING',
            failure_count INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS task_queue (
            task_id TEXT PRIMARY KEY,
            job_id TEXT NOT NULL DEFAULT '',
            workflow_id TEXT NOT NULL,
            os_number TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'queued',
            attempts INTEGER NOT NULL DEFAULT 0,
            error TEXT NOT NULL DEFAULT '',
            run_id TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            started_at TEXT NOT NULL DEFAULT '',
            finished_at TEXT NOT NULL DEFAULT ''
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS infra_checks (
            node_id TEXT PRIMARY KEY,
            node_name TEXT NOT NULL,
            role TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            status TEXT NOT NULL,
            latency_ms REAL,
            details TEXT NOT NULL DEFAULT '',
            checked_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)


def _m004_runs_os_link(conn: sqlite3.Connection) -> None:
    cols = {r[1] for r in conn.execute("PRAGMA table_info(runs)").fetchall()}
    if "os_number" not in cols:
        conn.execute("ALTER TABLE runs ADD COLUMN os_number TEXT NOT NULL DEFAULT ''")


MIGRATIONS: list[tuple[int, str, Callable[[sqlite3.Connection], None]]] = [
    (1, "core_tables", _m001_core_tables),
    (2, "service_desk_and_audit", _m002_service_desk_and_audit),
    (3, "automation_infra_settings", _m003_automation_infra_settings),
    (4, "runs_os_link", _m004_runs_os_link),
]


def ensure_db(db_path: Path | None = None) -> Path:
    """Create SQLite database if needed and apply pending migrations idempotently."""
    target = db_path or DEFAULT_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(target) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )
        """)
        applied = {
            row[0] for row in conn.execute("SELECT version FROM schema_migrations").fetchall()
        }
        for version, name, fn in MIGRATIONS:
            if version not in applied:
                fn(conn)
                conn.execute(
                    "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                    (version, name, datetime.now(timezone.utc).isoformat()),
                )
    return target


def get_conn(db_path: Path | None = None) -> sqlite3.Connection:
    target = ensure_db(db_path)
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
