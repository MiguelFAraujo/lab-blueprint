#!/usr/bin/env python3
"""Execute standardized FieldOps adapters, parse outputs, record SQLite history, and generate audit report."""
from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from adapters import ToolAdapter, build_adapters
from fieldops_core import DB_PATH, ROOT, STATUS_PATH, WORKFLOWS, _run_allowed, init_db, run_workflow


def validate_all_adapters() -> dict:
    """Run workflows, execute each standardized adapter parser, and persist verified states."""
    init_db()
    workflow_runs = {wf_id: run_workflow(wf_id) for wf_id in WORKFLOWS}
    adapters_out: dict[str, dict] = {}
    audit_rows: list[dict] = []

    for ad in build_adapters():
        now = datetime.now(timezone.utc).isoformat()
        wf_run = workflow_runs.get(ad.workflow_id)
        evidence_ref = f"reports/{wf_run['run_id']}.json" if wf_run else "direct-smoke"

        if not shutil.which(ad.binary):
            state = "NOT_TESTED"
            parsed = {}
            err_msg = "binary not installed"
            duration = 0.0
        else:
            res = _run_allowed(ad.argv, timeout=20)
            duration = res["duration_seconds"]
            if res["status"] != "OK":
                state = "BLOCKED"
                parsed = {}
                err_msg = res["stderr"] or f"rc={res['returncode']}"
            else:
                try:
                    parsed = ad.parser(res["stdout"], res["stderr"], res["returncode"])
                    state = "CALLABLE" if ad.version_check_only else "VALIDATED"
                    err_msg = ""
                except Exception as exc:
                    state = "BLOCKED"
                    parsed = {}
                    err_msg = f"parser_error: {exc}"

        adapters_out[ad.tool_id] = {
            "status": "validated" if state == "VALIDATED" else state.lower(),
            "quality_state": state,
            "version_check_only": ad.version_check_only,
            "smoke_test_passed": state in {"VALIDATED", "CALLABLE"},
            "workflow_id": ad.workflow_id,
            "purpose": ad.purpose,
            "command_preview": " ".join(ad.argv[:3]),
            "duration_seconds": duration,
            "parsed_summary": parsed,
            "evidence_ref": evidence_ref,
            "error": err_msg,
            "validated_at": now,
        }
        audit_rows.append(
            {
                "tool_id": ad.tool_id,
                "category": ad.category,
                "quality_state": state,
                "version_check_only": ad.version_check_only,
                "purpose": ad.purpose,
                "command": " ".join(ad.argv),
                "duration_seconds": duration,
                "parsed": parsed,
                "error": err_msg,
                "evidence_ref": evidence_ref,
            }
        )
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO adapter_runs (tool_id, quality_state, workflow_id, executed_at, duration_seconds, evidence_ref, parsed_json, error) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (ad.tool_id, state, ad.workflow_id, now, duration, evidence_ref, json.dumps(parsed, ensure_ascii=False), err_msg),
            )

    STATUS_PATH.write_text(
        json.dumps({"schema_version": 2, "adapters": adapters_out}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    _write_audit_markdown(audit_rows)
    validated_cnt = sum(1 for r in audit_rows if r["quality_state"] == "VALIDATED")
    callable_cnt = sum(1 for r in audit_rows if r["quality_state"] == "CALLABLE")
    blocked_cnt = sum(1 for r in audit_rows if r["quality_state"] == "BLOCKED")
    return {
        "validated_functional": validated_cnt,
        "callable_only": callable_cnt,
        "blocked": blocked_cnt,
        "total_audited": len(audit_rows),
        "workflows": {k: v["status"] for k, v in workflow_runs.items()},
    }


def _write_audit_markdown(rows: list[dict]) -> None:
    doc_path = ROOT / "docs" / "ADAPTER_AUDIT.md"
    val = [r for r in rows if r["quality_state"] == "VALIDATED"]
    cal = [r for r in rows if r["quality_state"] == "CALLABLE"]
    blk = [r for r in rows if r["quality_state"] == "BLOCKED"]

    lines = [
        "# Auditoria Funcional dos Adaptadores — Missão 004",
        "",
        f"- **Integrações funcionais validadas (`VALIDATED`)**: `{len(val)}`",
        f"- **Apenas invocáveis / verificação de versão (`CALLABLE`)**: `{len(cal)}`",
        f"- **Bloqueadas / com falha (`BLOCKED`)**: `{len(blk)}`",
        "",
        "## Adaptadores Funcionais Validados",
        "",
        "| ID | Categoria | Objetivo | Duração | Resultado Parseado |",
        "|---|---|---|---|---|",
    ]
    for r in val:
        parsed_txt = json.dumps(r["parsed"], ensure_ascii=False)[:80]
        lines.append(f"| `{r['tool_id']}` | {r['category']} | {r['purpose']} | {r['duration_seconds']}s | `{parsed_txt}` |")

    lines.extend([
        "",
        "## Ferramentas Apenas Invocáveis (`CALLABLE` — Pendentes de Integração Funcional)",
        "",
        "| ID | Categoria | Motivo / Estado |",
        "|---|---|---|",
    ])
    for r in cal:
        lines.append(f"| `{r['tool_id']}` | {r['category']} | Apenas checagem de versão (`--version`/`-V`) |")

    if blk:
        lines.extend(["", "## Bloqueadas / Falhas (`BLOCKED`)", "", "| ID | Erro |", "|---|---|"])
        for r in blk:
            lines.append(f"| `{r['tool_id']}` | `{r['error']}` |")

    doc_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    summary = validate_all_adapters()
    print(
        f"Auditoria concluída -> VALIDATED: {summary['validated_functional']} | "
        f"CALLABLE: {summary['callable_only']} | BLOCKED: {summary['blocked']}"
    )
