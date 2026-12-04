#!/usr/bin/env python3
"""Read-only Kali tool inventory and functional adapter coverage gate."""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from fieldops_core import ROOT, coverage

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
                        help="return exit code 3 when functional validated adapters are below 40%%")
    args = parser.parse_args()

    cov = coverage()
    rows = []
    for item in cov["installed"] + cov["not_installed"]:
        rows.append({
            "id": item["id"],
            "binary": item["binary"],
            "category": item["category"],
            "mode": item["mode"],
            "eligible": bool(item.get("eligible", True)),
            "installed": item["installed"],
            "path": item.get("path") or "",
            "package": package_owner(item.get("path")) if item["installed"] else None,
            "quality_state": item["quality_state"],
            "adapter_status": item["adapter_status"],
            "workflow_id": item.get("workflow_id") or "",
            "evidence_ref": item.get("evidence_ref") or "",
            "validated": item["validated"],
        })

    OUT.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "host": "local-kali",
        "catalog_entries": cov["catalog_entries"],
        "eligible_installed": cov["eligible_installed"],
        "callable_adapters": cov["callable_adapters"],
        "callable_percent": cov["callable_percent"],
        "validated_adapters": cov["validated_adapters"],
        "required_validated_adapters": cov["required_validated_adapters"],
        "coverage_percent": cov["coverage_percent"],
        "gate": cov["gate"],
        "categories": cov["categories"],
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

    print(f"Catálogo: {cov['catalog_entries']}")
    print(f"A. Ferramentas elegíveis instaladas: {cov['eligible_installed']}")
    print(f"B. Invocações verificadas (CALLABLE+): {cov['callable_adapters']}/{cov['eligible_installed']} ({cov['callable_percent']:.2f}%)")
    print(f"C. Integrações funcionais validadas: {cov['validated_adapters']}/{cov['eligible_installed']} ({cov['coverage_percent']:.2f}%)")
    print(f"Meta mínima funcional (40%): {cov['required_validated_adapters']} — {cov['gate']}")
    print(f"Relatórios: {OUT}")
    if args.strict and cov["gate"] != "PASS":
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
