#!/usr/bin/env python3
"""SebastianCom FieldOps core: dynamic Kali inventory and fixed read-only workflows."""
from __future__ import annotations

import json
import math
import shutil
import sqlite3
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "config" / "tool-catalog.json"
STATUS_PATH = ROOT / "config" / "adapter-status.json"
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "fieldops.sqlite3"
OUTPUT_LIMIT = 16000
ALLOWED_READONLY = {
    "uname", "lscpu", "free", "lsblk", "df", "ip", "findmnt",
    "lspci", "lsusb", "lshw", "inxi", "sensors", "smartctl",
    "nvme", "ethtool", "dig", "host", "whois", "capinfos",
    "tshark", "exiftool", "file", "sha256sum", "strings",
    "readelf", "objdump", "bandit", "semgrep", "shellcheck",
    "ruff", "pytest", "gitleaks", "trivy", "syft", "grype",
    "pandoc", "jq", "sqlite3", "lynis", "clamscan", "yara",
}
WORKFLOWS: dict[str, dict[str, Any]] = {
    "hardware_quick": {
        "name": "Diagnóstico rápido de hardware",
        "description": "CPU, RAM, sistema, volumes e espaço livre; somente leitura.",
        "mode": "read_only",
        "commands": [
            ["uname", "-a"],
            ["lscpu"],
            ["free", "-h"],
            ["lsblk", "-o", "NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT,MODEL"],
            ["df", "-hT"],
        ],
    },
    "network_baseline": {
        "name": "Baseline de rede local",
        "description": "Interfaces e rotas locais; sem varredura de outros hosts.",
        "mode": "read_only",
        "commands": [
            ["ip", "-brief", "address"],
            ["ip", "route"],
            ["ip", "link", "show"],
        ],
    },
    "storage_inventory": {
        "name": "Inventário de armazenamento",
        "description": "Dispositivos, partições e montagens; sem escrita nas mídias.",
        "mode": "read_only",
        "commands": [
            ["lsblk", "-J", "-o", "NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT,MODEL"],
            ["findmnt", "-J"],
            ["df", "-hT"],
        ],
    },
}


def load_catalog() -> list[dict[str, Any]]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def load_adapter_status() -> dict[str, Any]:
    if STATUS_PATH.exists():
        return json.loads(STATUS_PATH.read_text(encoding="utf-8"))
    example = ROOT / "config" / "adapter-status.example.json"
    if example.exists():
        return json.loads(example.read_text(encoding="utf-8"))
    return {"adapters": {}}


def inventory() -> list[dict[str, Any]]:
    rows = []
    for item in load_catalog():
        binary = item["binary"]
        path = shutil.which(binary)
        state = load_adapter_status().get("adapters", {}).get(item["id"], {})
        validated = bool(
            path and item.get("eligible", True)
            and state.get("status") == "validated"
            and state.get("smoke_test_passed") is True
            and state.get("workflow_id")
            and state.get("evidence_ref")
        )
        rows.append({
            **item,
            "installed": bool(path),
            "path": path,
            "adapter_status": state.get("status", "not_implemented"),
            "validated": validated,
        })
    return rows


def coverage() -> dict[str, Any]:
    rows = inventory()
    installed = [x for x in rows if x.get("eligible", True) and x["installed"]]
    validated = [x for x in installed if x["validated"]]
    required = math.ceil(len(installed) * 0.40)
    pct = (len(validated) / len(installed) * 100) if installed else 0.0
    return {
        "catalog_entries": len(rows),
        "eligible_installed": len(installed),
        "validated_adapters": len(validated),
        "required_validated_adapters": required,
        "coverage_percent": round(pct, 2),
        "gate": "PASS" if installed and len(validated) >= required else "PENDING",
        "installed": installed,
        "not_installed": [x for x in rows if not x["installed"]],
    }


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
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


def recent_runs(limit: int = 10) -> list[dict[str, Any]]:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT run_id, workflow_id, started_at, duration_seconds, status "
            "FROM runs ORDER BY started_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def _run_allowed(argv: Sequence[str], timeout: int = 20) -> dict[str, Any]:
    if not argv or argv[0] not in ALLOWED_READONLY:
        raise ValueError("Executable outside FieldOps read-only allowlist.")
    if any("\x00" in part for part in argv):
        raise ValueError("NUL byte rejected.")
    if not 1 <= timeout <= 60:
        raise ValueError("Timeout outside permitted range.")
    started = time.monotonic()
    try:
        proc = subprocess.run(
            list(argv), shell=False, capture_output=True, text=True,
            timeout=timeout, check=False,
            env={"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"},
        )
        return {
            "argv": list(argv), "returncode": proc.returncode,
            "status": "OK" if proc.returncode == 0 else "ERROR",
            "stdout": (proc.stdout or "")[:OUTPUT_LIMIT],
            "stderr": (proc.stderr or "")[:OUTPUT_LIMIT],
            "duration_seconds": round(time.monotonic() - started, 3),
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "argv": list(argv), "returncode": 124, "status": "TIMEOUT",
            "stdout": str(exc.stdout or "")[:OUTPUT_LIMIT],
            "stderr": str(exc.stderr or "")[:OUTPUT_LIMIT],
            "duration_seconds": round(time.monotonic() - started, 3),
        }


def run_workflow(workflow_id: str) -> dict[str, Any]:
    if workflow_id not in WORKFLOWS:
        raise ValueError("Workflow not found. Arbitrary commands are not accepted.")
    profile = WORKFLOWS[workflow_id]
    started_at = datetime.now(timezone.utc).isoformat()
    started = time.monotonic()
    steps = []
    for argv in profile["commands"]:
        if not shutil.which(argv[0]):
            steps.append({"argv": argv, "status": "NOT_INSTALLED"})
        else:
            steps.append(_run_allowed(argv))
    duration = round(time.monotonic() - started, 3)
    failed = any(x["status"] not in {"OK", "NOT_INSTALLED"} for x in steps)
    result = {
        "workflow_id": workflow_id,
        "workflow_name": profile["name"],
        "mode": profile["mode"],
        "started_at": started_at,
        "duration_seconds": duration,
        "status": "ATTENTION" if failed else "OK",
        "steps": steps,
    }
    init_db()
    run_id = str(uuid.uuid4())
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?)",
            (run_id, workflow_id, started_at, duration, result["status"],
             json.dumps(result, ensure_ascii=False)),
        )
    result["run_id"] = run_id
    report_dir = ROOT / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / f"{run_id}.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return result


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUT = ROOT / "data" / "inventory"
    OUT.mkdir(parents=True, exist_ok=True)
    rows = inventory()
    summary = coverage()
    (OUT / "tool-inventory.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"Catálogo: {summary['catalog_entries']} | "
        f"Instaladas: {summary['eligible_installed']} | "
        f"Validadas: {summary['validated_adapters']} | "
        f"Meta: {summary['required_validated_adapters']} | "
        f"Cobertura: {summary['coverage_percent']}% | Gate: {summary['gate']}"
    )
