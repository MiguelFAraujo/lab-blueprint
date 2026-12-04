#!/usr/bin/env python3
"""Read-only Kali tool inventory and real adapter coverage gate."""
from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "config" / "tool-catalog.json"
STATUS = ROOT / "config" / "adapter-status.json"
OUT = ROOT / "data" / "inventory"


def package_owner(path: str | None) -> str | None:
    if not path:
        return None
    try:
        result = subprocess.run(
            ["dpkg-query", "-S", path],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    return result.stdout.splitlines()[0].split(": ", 1)[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true",
                        help="return exit code 3 when validated adapters are below 40%%")
    args = parser.parse_args()

    catalog: list[dict[str, Any]] = json.loads(CATALOG.read_text(encoding="utf-8"))
    adapter_state: dict[str, Any] = {}
    if STATUS.exists():
        adapter_state = json.loads(STATUS.read_text(encoding="utf-8"))
    adapters = adapter_state.get("adapters", {})

    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in catalog:
        tool_id = item["id"]
        binary = item["binary"]
        if tool_id in seen:
            raise SystemExit(f"Duplicate tool id in catalog: {tool_id}")
        seen.add(tool_id)
        path = shutil.which(binary)
        state = adapters.get(tool_id, {})
        validated = bool(
            path
            and item.get("eligible", True)
            and state.get("status") == "validated"
            and state.get("smoke_test_passed") is True
            and state.get("workflow_id")
            and state.get("evidence_ref")
        )
        rows.append({
            "id": tool_id,
            "binary": binary,
            "category": item["category"],
            "mode": item["mode"],
            "eligible": bool(item.get("eligible", True)),
            "installed": bool(path),
            "path": path or "",
            "package": package_owner(path),
            "adapter_status": state.get("status", "not_implemented"),
            "workflow_id": state.get("workflow_id", ""),
            "smoke_test_passed": bool(state.get("smoke_test_passed", False)),
            "evidence_ref": state.get("evidence_ref", ""),
            "validated": validated,
            "reason": state.get("reason", ""),
        })

    eligible_installed = [r for r in rows if r["eligible"] and r["installed"]]
    validated = [r for r in eligible_installed if r["validated"]]
    denominator = len(eligible_installed)
    numerator = len(validated)
    required = math.ceil(denominator * 0.40)
    percentage = (numerator / denominator * 100.0) if denominator else 0.0
    passed = denominator > 0 and numerator >= required

    OUT.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "host": "local-kali",
        "catalog_entries": len(rows),
        "eligible_installed": denominator,
        "validated_adapters": numerator,
        "required_validated_adapters": required,
        "coverage_percent": round(percentage, 2),
        "gate": "PASS" if passed else "PENDING",
        "tools": rows,
    }
    (OUT / "tool-inventory.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    fields = list(rows[0].keys()) if rows else []
    with (OUT / "tool-coverage.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Catálogo: {len(rows)}")
    print(f"Ferramentas elegíveis instaladas: {denominator}")
    print(f"Adaptadores validados: {numerator}/{denominator}")
    print(f"Meta mínima (40%): {required}")
    print(f"Cobertura: {percentage:.2f}% — {report['gate']}")
    print(f"Relatórios: {OUT}")
    if args.strict and not passed:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
