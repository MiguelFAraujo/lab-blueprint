#!/usr/bin/env python3
"""Execute all read-only FieldOps workflows and record evidence-backed adapter status."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from fieldops_core import STATUS_PATH, WORKFLOWS, load_catalog, run_workflow


def validate_all_workflows() -> dict:
    """Run every registered read-only workflow and record validated tool adapters."""
    catalog = load_catalog()
    by_binary = {item["binary"]: item["id"] for item in catalog}
    adapters: dict[str, dict] = {}
    run_summaries: list[dict] = []

    for workflow_id in WORKFLOWS:
        res = run_workflow(workflow_id)
        run_summaries.append(
            {
                "workflow_id": workflow_id,
                "run_id": res["run_id"],
                "status": res["status"],
                "duration_seconds": res["duration_seconds"],
            }
        )
        for step in res["steps"]:
            binary = step["argv"][0]
            tool_id = by_binary.get(binary)
            if not tool_id:
                continue
            if step["status"] == "OK" and tool_id not in adapters:
                adapters[tool_id] = {
                    "status": "validated",
                    "smoke_test_passed": True,
                    "workflow_id": workflow_id,
                    "evidence_ref": f"reports/{res['run_id']}.json",
                    "validated_at": datetime.now(timezone.utc).isoformat(),
                }

    payload = {"schema_version": 1, "adapters": adapters}
    STATUS_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"validated_count": len(adapters), "runs": run_summaries}


if __name__ == "__main__":
    summary = validate_all_workflows()
    print(f"Adaptadores validados com evidência: {summary['validated_count']}")
    for r in summary["runs"]:
        print(f"  - {r['workflow_id']}: {r['status']} ({r['duration_seconds']}s) -> {r['run_id']}")
