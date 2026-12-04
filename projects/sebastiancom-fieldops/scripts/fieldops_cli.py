#!/usr/bin/env python3
"""IDT FieldOps official CLI — operate diagnostics, Service Desk, schedules, infra, and reports from terminal."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fieldops.audit import list_audit_events  # noqa: E402
from fieldops.connectors import check_all_connectors  # noqa: E402
from fieldops.infra import check_infrastructure  # noqa: E402
from fieldops.reports import generate_report_html  # noqa: E402
from fieldops.scheduler import collect_due_jobs, create_schedule, process_queue  # noqa: E402
from fieldops.service_desk import create_order, list_orders, register_device  # noqa: E402
from fieldops_core import WORKFLOWS, coverage, run_workflow  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="idt-fieldops", description="IDT FieldOps CLI (Inteligência do Topo)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Exibir cobertura funcional e Gate 40%%")
    sub.add_parser("workflows", help="Listar workflows read-only autorizados")

    p_run = sub.add_parser("run", help="Executar workflow autorizado")
    p_run.add_argument("workflow_id", choices=sorted(WORKFLOWS.keys()))
    p_run.add_argument("--os", default="", help="Número da OS vinculada")

    p_dev = sub.add_parser("device-create", help="Cadastrar equipamento")
    p_dev.add_argument("--type", required=True)
    p_dev.add_argument("--mfg", required=True)
    p_dev.add_argument("--model", required=True)
    p_dev.add_argument("--serial", default="")

    p_os = sub.add_parser("os-create", help="Abrir Ordem de Serviço no IDT Service Desk")
    p_os.add_argument("--device", required=True)
    p_os.add_argument("--client", required=True)
    p_os.add_argument("--issue", required=True)
    p_os.add_argument("--consent", action="store_true")

    sub.add_parser("os-list", help="Listar Ordens de Serviço")

    p_sch = sub.add_parser("schedule", help="Agendar workflow persistente")
    p_sch.add_argument("workflow_id", choices=sorted(WORKFLOWS.keys()))
    p_sch.add_argument("--recurrence", default="interval", choices=("interval", "daily", "weekly"))
    p_sch.add_argument("--minutes", type=int, default=60)
    p_sch.add_argument("--now", action="store_true")

    sub.add_parser("tick", help="Processar agendamentos vencidos e fila")
    sub.add_parser("infra", help="Verificar saúde dos nós e infraestrutura")
    sub.add_parser("connectors", help="Verificar IDT-OS, IDT Atendimento e n8n")
    sub.add_parser("audit", help="Exibir últimos eventos da trilha de auditoria")

    p_rep = sub.add_parser("report", help="Gerar laudo técnico HTML para um run_id")
    p_rep.add_argument("run_id")
    p_rep.add_argument("--os", default="")
    p_rep.add_argument("--conclusion", default="")

    args = parser.parse_args(argv)

    if args.cmd == "status":
        cov = coverage()
        out = {
            "platform": "IDT FieldOps",
            "eligible_installed": cov["eligible_installed"],
            "callable_adapters": cov["callable_adapters"],
            "validated_adapters": cov["validated_adapters"],
            "coverage_percent": cov["coverage_percent"],
            "gate": cov["gate"],
        }
    elif args.cmd == "workflows":
        out = [{"id": k, "name": v["name"], "tools": len(v["commands"])} for k, v in WORKFLOWS.items()]
    elif args.cmd == "run":
        out = run_workflow(args.workflow_id, os_number=args.os, actor="cli")
    elif args.cmd == "device-create":
        out = register_device(args.type, args.mfg, args.model, serial_ref=args.serial, actor="cli")
    elif args.cmd == "os-create":
        out = create_order(args.device, args.client, args.issue, client_consent=args.consent, actor="cli")
    elif args.cmd == "os-list":
        out = list_orders()
    elif args.cmd == "schedule":
        out = create_schedule(args.workflow_id, WORKFLOWS, recurrence=args.recurrence, interval_minutes=args.minutes, start_immediately=args.now, actor="cli")
    elif args.cmd == "tick":
        due = collect_due_jobs(WORKFLOWS)
        ran = process_queue(lambda wf, os_number="": run_workflow(wf, os_number=os_number, actor="cli-scheduler"), max_tasks=2)
        out = {"enqueued": len(due), "processed": ran}
    elif args.cmd == "infra":
        out = check_infrastructure(actor="cli")
    elif args.cmd == "connectors":
        out = check_all_connectors()
    elif args.cmd == "audit":
        out = list_audit_events(limit=25)
    elif args.cmd == "report":
        res = generate_report_html(args.run_id, os_number=args.os, conclusion=args.conclusion)
        out = {"run_id": res["run_id"], "html_path": res["html_path"]}
    else:
        return 2

    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
