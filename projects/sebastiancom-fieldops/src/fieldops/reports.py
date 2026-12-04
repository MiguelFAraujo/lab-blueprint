"""Professional HTML technical report generation under IDT FieldOps · SebastianCom."""
from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from fieldops.audit import record_audit
from fieldops.db import ROOT, get_conn


def generate_report_html(
    run_id: str,
    os_number: str = "",
    conclusion: str = "",
    output_dir: Path | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    with get_conn(db_path) as conn:
        run_row = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,)).fetchone()
        if not run_row:
            raise ValueError(f"Execução não encontrada: {run_id}")
        run_data = json.loads(run_row["result_json"])
        effective_os = os_number or run_row["os_number"] or ""
        order_info = None
        if effective_os:
            order_row = conn.execute(
                "SELECT o.*, d.device_type, d.manufacturer, d.model, d.serial_ref "
                "FROM service_orders o JOIN devices d ON o.device_id = d.device_id "
                "WHERE o.os_number = ?",
                (effective_os,),
            ).fetchone()
            if order_row:
                order_info = dict(order_row)

    steps_rows = []
    alerts = []
    for step in run_data.get("steps", []):
        cmd = " ".join(step.get("argv", []))
        st = step.get("status", "UNKNOWN")
        dur = step.get("duration_seconds", 0)
        rc = step.get("returncode", "-")
        preview = (step.get("stdout") or step.get("stderr") or "").strip()[:500]
        if st not in {"OK", "NOT_INSTALLED"}:
            alerts.append(f"Passo '{cmd}' retornou {st} (rc={rc})")
        steps_rows.append(
            f"<tr><td><code>{html.escape(cmd)}</code></td>"
            f"<td><span class='badge b-{html.escape(st.lower())}'>{html.escape(st)}</span></td>"
            f"<td>{dur}s</td>"
            f"<td><pre>{html.escape(preview or '(sem saída)')}</pre></td></tr>"
        )

    equip_block = (
        f"<p><strong>Ordem de Serviço (IDT Service Desk / SebastianCom):</strong> {html.escape(order_info['os_number'])} | "
        f"<strong>Cliente Ref:</strong> {html.escape(order_info['client_ref'])} | "
        f"<strong>Consentimento:</strong> {'Sim' if order_info['client_consent'] else 'Não registrado'}</p>"
        f"<p><strong>Equipamento:</strong> {html.escape(order_info['device_type'])} — "
        f"{html.escape(order_info['manufacturer'])} {html.escape(order_info['model'])} "
        f"(Ref/Serial: {html.escape(order_info['serial_ref'] or 'N/A')})</p>"
        f"<p><strong>Queixa relatada:</strong> {html.escape(order_info['reported_issue'])}</p>"
        if order_info
        else "<p><strong>Equipamento analisado:</strong> Estação local / Execução avulsa sem OS vinculada.</p>"
    )

    tech_conclusion = conclusion or (order_info["solution"] if order_info and order_info["solution"] else (
        "Diagnóstico técnico concluído sem falhas críticas." if not alerts
        else f"Atenção necessária: {len(alerts)} ocorrência(s) identificada(s) durante o procedimento."
    ))

    report_html = f"""<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8">
  <title>Laudo Técnico IDT FieldOps — {html.escape(run_id)}</title>
  <style>
    body{{font-family:'Sora',system-ui,-apple-system,sans-serif;background:#f6f7f1;color:#05080d;margin:0;padding:32px}}
    .sheet{{max-width:980px;margin:auto;background:#fff;border:1px solid #dce2d6;border-radius:14px;padding:32px;box-shadow:0 12px 34px rgba(5,8,13,.08)}}
    .head{{display:flex;justify-content:space-between;align-items:center;border-bottom:3px solid #0077ed;padding-bottom:16px;margin-bottom:24px}}
    .brand{{font-size:20px;font-weight:800;color:#05080d}} .brand span{{color:#0077ed}}
    .sub{{font-size:11px;color:#64748b;letter-spacing:.6px}}
    .meta{{background:#f1f5f9;border-radius:10px;padding:16px;margin-bottom:20px;font-size:13px;line-height:1.6}}
    h2{{font-size:16px;color:#05080d;border-left:4px solid #35c7df;padding-left:10px;margin:22px 0 10px}}
    table{{width:100%;border-collapse:collapse;font-size:12px}}
    th,td{{padding:10px;border-bottom:1px solid #e2e8f0;text-align:left;vertical-align:top}}
    th{{background:#05080d;color:#f8fafc;font-size:11px;letter-spacing:.5px}}
    code,pre{{font-family:'JetBrains Mono',monospace}}
    pre{{margin:0;white-space:pre-wrap;font-size:11px;max-height:140px;overflow:auto;color:#334155}}
    .badge{{padding:2px 8px;border-radius:4px;font-weight:700;font-size:11px}}
    .b-ok{{background:#dcfce7;color:#15803d}} .b-error,.b-timeout{{background:#fee2e2;color:#b91c1c}} .b-not_installed{{background:#e2e8f0;color:#475569}}
    .foot{{margin-top:24px;padding-top:14px;border-top:1px solid #e2e8f0;font-size:11px;color:#64748b;display:flex;justify-content:space-between}}
  </style>
</head>
<body>
  <article class="sheet">
    <header class="head">
      <div><div class="brand">IDT <span>FieldOps</span> · Laudo Técnico</div><div class="sub">Inteligência do Topo · Unidade Técnica SebastianCom</div></div>
      <div><strong>Run ID:</strong> <code>{html.escape(run_id)}</code></div>
    </header>
    <section class="meta">
      <p><strong>Workflow / Objetivo:</strong> {html.escape(run_data.get('workflow_name', run_data.get('workflow_id', '')))} (<code>{html.escape(run_data.get('workflow_id', ''))}</code>)</p>
      <p><strong>Data/Hora (UTC):</strong> {html.escape(run_data.get('started_at', ''))} | <strong>Duração:</strong> {run_data.get('duration_seconds', 0)}s | <strong>Estado:</strong> {html.escape(run_data.get('status', ''))}</p>
      {equip_block}
    </section>
    <h2>Procedimentos Realizados e Resultados</h2>
    <table>
      <thead><tr><th>Comando / Ferramenta</th><th>Estado</th><th>Duração</th><th>Evidência / Saída</th></tr></thead>
      <tbody>{''.join(steps_rows)}</tbody>
    </table>
    <h2>Alertas Identificados</h2>
    <ul>{''.join(f'<li>{html.escape(a)}</li>' for a in alerts) or '<li>Nenhum alerta registrado.</li>'}</ul>
    <h2>Conclusão Técnica</h2>
    <p>{html.escape(tech_conclusion)}</p>
    <footer class="foot">
      <span>Evidência JSON: reports/{html.escape(run_id)}.json</span>
      <span>IDT FieldOps · Inteligência do Topo (Local-First)</span>
    </footer>
  </article>
</body>
</html>
"""
    target_dir = output_dir or (ROOT / "reports")
    target_dir.mkdir(parents=True, exist_ok=True)
    out_file = target_dir / f"{run_id}.html"
    out_file.write_text(report_html, encoding="utf-8")
    record_audit("report.generate", "report", run_id, "OK", details={"html_path": str(out_file), "os_number": effective_os}, db_path=db_path)
    return {"run_id": run_id, "html_path": str(out_file), "html": report_html}
