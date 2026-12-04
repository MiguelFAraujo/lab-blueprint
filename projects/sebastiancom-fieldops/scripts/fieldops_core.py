#!/usr/bin/env python3
"""SebastianCom FieldOps core: dynamic Kali inventory, quality states, and read-only workflows."""
from __future__ import annotations

import json
import math
import shutil
import sqlite3
import subprocess
import time
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from fieldops.audit import record_audit
from fieldops.db import ensure_db, get_conn

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
CATALOG_PATH = ROOT / "config" / "tool-catalog.json"
STATUS_PATH = ROOT / "config" / "adapter-status.json"
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "fieldops.sqlite3"
OUTPUT_LIMIT = 16000
ALLOWED_READONLY = {
    "uname", "lscpu", "free", "lsblk", "df", "ip", "findmnt",
    "lspci", "lsusb", "lshw", "inxi", "sensors", "smartctl",
    "nvme", "ethtool", "dig", "host", "whois", "traceroute",
    "capinfos", "captype", "editcap", "mergecap", "text2pcap", "reordercap",
    "tshark", "exiftool", "file", "sha256sum", "hashdeep", "ssdeep",
    "strings", "xxd", "binwalk", "binwalk3", "7z", "pdfid", "pdf-parser",
    "rifiuti2", "ewfinfo", "readelf", "objdump", "r2", "gdb", "upx",
    "apktool", "jadx", "bandit", "semgrep", "shellcheck", "ruff",
    "pytest", "gitleaks", "trivy", "syft", "grype", "pandoc",
    "jq", "sqlite3", "lynis", "clamscan", "yara", "aide", "rkhunter",
    "hdparm", "parted", "blkid", "udisksctl",
    "iw", "rfkill", "bluetoothctl", "btmgmt",
}
WORKFLOWS: dict[str, dict[str, Any]] = {
    "hardware_quick": {
        "name": "Diagnóstico rápido de hardware",
        "description": "CPU, RAM, sistema, volumes e espaço livre; somente leitura.",
        "mode": "read_only",
        "commands": [
            ["uname", "-a"],
            ["lscpu", "-J"],
            ["free", "-m"],
            ["lsblk", "-J", "-b", "-o", "NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT,MODEL"],
            ["df", "-PT"],
        ],
    },
    "hardware_extended": {
        "name": "Inventário estendido de hardware",
        "description": "Barramentos PCI/USB, sensores térmicos, discos e dispositivos SMART; somente leitura.",
        "mode": "read_only",
        "commands": [
            ["lspci"],
            ["lsusb"],
            ["sensors", "-j"],
            ["udisksctl", "status"],
            ["smartctl", "--scan"],
        ],
    },
    "network_baseline": {
        "name": "Baseline de rede local",
        "description": "Interfaces, drivers NIC, resolução DNS local e traceroute loopback.",
        "mode": "read_only",
        "commands": [
            ["ip", "-j", "addr", "show"],
            ["ethtool", "-i", "eth0"],
            ["dig", "+short", "localhost"],
            ["host", "localhost"],
            ["traceroute", "-n", "-m", "2", "127.0.0.1"],
        ],
    },
    "storage_inventory": {
        "name": "Inventário de armazenamento",
        "description": "Dispositivos, partições e montagens; sem escrita nas mídias.",
        "mode": "read_only",
        "commands": [
            ["lsblk", "-J", "-b", "-o", "NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT,MODEL"],
            ["findmnt", "-J"],
            ["df", "-PT"],
        ],
    },
    "wireless_inventory": {
        "name": "Inventário wireless e Bluetooth",
        "description": "Interfaces Wi-Fi, rfkill JSON e controladores Bluetooth; somente leitura.",
        "mode": "read_only",
        "commands": [
            ["iw", "dev"],
            ["rfkill", "-J"],
            ["btmgmt", "info"],
        ],
    },
    "forensics_triage": {
        "name": "Triagem forense (somente leitura)",
        "description": "Identificação de arquivos, hashes, metadados e análise em fixtures locais.",
        "mode": "read_only",
        "commands": [
            ["file", "-b", str(FIXTURES / "sample.txt")],
            ["strings", str(FIXTURES / "sample.txt")],
            ["xxd", "-l", "32", str(FIXTURES / "sample.txt")],
            ["sha256sum", str(FIXTURES / "sample.txt")],
            ["hashdeep", str(FIXTURES / "sample.txt")],
            ["ssdeep", "-s", str(FIXTURES / "sample.txt")],
            ["exiftool", "-j", str(FIXTURES / "sample.pdf")],
            ["7z", "l", str(FIXTURES / "sample.zip")],
            ["pdfid", str(FIXTURES / "sample.pdf")],
            ["pdf-parser", "--stats", str(FIXTURES / "sample.pdf")],
            ["binwalk", str(FIXTURES / "sample.zip")],
            ["binwalk3", str(FIXTURES / "sample.zip")],
        ],
    },
    "firmware_inspect": {
        "name": "Inspeção de binários e firmware",
        "description": "Análise estática real de cabeçalhos ELF, seções e símbolos.",
        "mode": "read_only",
        "commands": [
            ["readelf", "-h", "/bin/ls"],
            ["objdump", "-f", "/bin/ls"],
            ["r2", "-q", "-c", "iI", "/bin/ls"],
            ["gdb", "-batch", "-ex", "file /bin/ls", "-ex", "info target"],
        ],
    },
    "traffic_pcap_inspect": {
        "name": "Inspeção de capturas PCAP",
        "description": "Análise e manipulação funcional de capturas PCAP em fixture local.",
        "mode": "read_only",
        "commands": [
            ["capinfos", "-M", str(FIXTURES / "sample.pcap")],
            ["captype", str(FIXTURES / "sample.pcap")],
            ["tshark", "-r", str(FIXTURES / "sample.pcap"), "-T", "fields", "-e", "frame.number", "-e", "ip.src"],
            ["editcap", "-F", "pcap", str(FIXTURES / "sample.pcap"), "/tmp/fieldops_editcap.pcap"],
            ["reordercap", str(FIXTURES / "sample.pcap"), "/tmp/fieldops_reorder.pcap"],
            ["mergecap", "-w", "/tmp/fieldops_merge.pcap", str(FIXTURES / "sample.pcap"), str(FIXTURES / "sample.pcap")],
            ["text2pcap", "-q", str(FIXTURES / "sample.hex"), "/tmp/fieldops_t2p.pcap"],
        ],
    },
    "security_and_reporting": {
        "name": "Auditoria defensiva e relatórios",
        "description": "Regras YARA, consulta JSON/SQLite e coleta da suíte de testes.",
        "mode": "read_only",
        "commands": [
            ["yara", str(FIXTURES / "sample.yara"), str(FIXTURES / "sample.txt")],
            ["jq", "-r", ".project", str(FIXTURES / "sample.json")],
            ["sqlite3", ":memory:", "select 42;"],
            ["pytest", "--collect-only", "-q"],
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
    adapter_map = load_adapter_status().get("adapters", {})
    for item in load_catalog():
        binary = item["binary"]
        path = shutil.which(binary)
        state = adapter_map.get(item["id"], {})
        quality_state = state.get("quality_state")
        if not quality_state:
            if state.get("status") == "validated" and state.get("smoke_test_passed") is True and state.get("evidence_ref"):
                quality_state = "CALLABLE" if state.get("version_check_only") else "VALIDATED"
            elif path:
                quality_state = "DETECTED"
            else:
                quality_state = "NOT_TESTED"

        validated = bool(
            path and item.get("eligible", True)
            and quality_state == "VALIDATED"
            and state.get("smoke_test_passed") is True
            and not state.get("version_check_only", False)
            and state.get("workflow_id")
            and state.get("evidence_ref")
        )
        callable_ok = bool(path and quality_state in {"CALLABLE", "FUNCTIONAL", "VALIDATED"})
        rows.append({
            **item,
            "installed": bool(path),
            "path": path,
            "quality_state": quality_state,
            "adapter_status": state.get("status", "not_implemented"),
            "callable_ok": callable_ok,
            "validated": validated,
            "duration_seconds": state.get("duration_seconds"),
            "parsed_summary": state.get("parsed_summary"),
            "workflow_id": state.get("workflow_id"),
            "evidence_ref": state.get("evidence_ref"),
        })
    return rows


def coverage() -> dict[str, Any]:
    rows = inventory()
    installed = [x for x in rows if x.get("eligible", True) and x["installed"]]
    callable_list = [x for x in installed if x["callable_ok"]]
    validated = [x for x in installed if x["validated"]]
    required = math.ceil(len(installed) * 0.40)
    pct = (len(validated) / len(installed) * 100) if installed else 0.0
    callable_pct = (len(callable_list) / len(installed) * 100) if installed else 0.0

    by_cat: dict[str, dict[str, int]] = defaultdict(lambda: {
        "installed": 0, "validated": 0, "callable": 0, "blocked": 0, "detected": 0
    })
    for x in installed:
        c = by_cat[x["category"]]
        c["installed"] += 1
        qs = x["quality_state"]
        if qs == "VALIDATED":
            c["validated"] += 1
        elif qs == "CALLABLE":
            c["callable"] += 1
        elif qs == "BLOCKED":
            c["blocked"] += 1
        else:
            c["detected"] += 1

    return {
        "catalog_entries": len(rows),
        "eligible_installed": len(installed),
        "callable_adapters": len(callable_list),
        "callable_percent": round(callable_pct, 2),
        "validated_adapters": len(validated),
        "required_validated_adapters": required,
        "coverage_percent": round(pct, 2),
        "gate": "PASS" if installed and len(validated) >= required else "PENDING",
        "categories": dict(sorted(by_cat.items())),
        "installed": installed,
        "not_installed": [x for x in rows if not x["installed"]],
    }


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ensure_db(DB_PATH)


def recent_runs(limit: int = 10) -> list[dict[str, Any]]:
    init_db()
    with get_conn(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT run_id, workflow_id, started_at, duration_seconds, status, os_number "
            "FROM runs ORDER BY started_at DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_run_detail(run_id: str) -> dict[str, Any]:
    init_db()
    with get_conn(DB_PATH) as conn:
        row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        if not row:
            raise ValueError(f"Execução não encontrada: {run_id}")
    data = json.loads(row["result_json"])
    data["run_id"] = row["run_id"]
    data["os_number"] = row["os_number"]
    return data


def recent_adapter_runs(limit: int = 20) -> list[dict[str, Any]]:
    init_db()
    with get_conn(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT tool_id, quality_state, workflow_id, executed_at, duration_seconds, evidence_ref "
            "FROM adapter_runs ORDER BY id DESC LIMIT ?", (limit,)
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


def run_workflow(workflow_id: str, os_number: str = "", actor: str = "operator") -> dict[str, Any]:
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
        "os_number": os_number,
        "started_at": started_at,
        "duration_seconds": duration,
        "status": "ATTENTION" if failed else "OK",
        "steps": steps,
    }
    init_db()
    run_id = str(uuid.uuid4())
    with get_conn(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO runs (run_id, workflow_id, started_at, duration_seconds, status, result_json, os_number) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (run_id, workflow_id, started_at, duration, result["status"],
             json.dumps(result, ensure_ascii=False), os_number),
        )
        if os_number:
            conn.execute(
                "UPDATE service_orders SET last_run_id = ?, updated_at = ? WHERE os_number = ?",
                (run_id, started_at, os_number),
            )
    result["run_id"] = run_id
    report_dir = ROOT / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / f"{run_id}.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    record_audit(
        "workflow.run",
        "workflow",
        run_id,
        result["status"],
        actor=actor,
        details={"workflow_id": workflow_id, "os_number": os_number, "duration": duration},
        db_path=DB_PATH,
    )
    return result


if __name__ == "__main__":
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUT = ROOT / "data" / "inventory"
    OUT.mkdir(parents=True, exist_ok=True)
    summary = coverage()
    (OUT / "tool-inventory.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(
        f"Catálogo: {summary['catalog_entries']} | "
        f"Instaladas: {summary['eligible_installed']} | "
        f"Callable+: {summary['callable_adapters']} ({summary['callable_percent']}%) | "
        f"Funcionais Validadas: {summary['validated_adapters']} ({summary['coverage_percent']}%) | "
        f"Meta: {summary['required_validated_adapters']} | Gate: {summary['gate']}"
    )
