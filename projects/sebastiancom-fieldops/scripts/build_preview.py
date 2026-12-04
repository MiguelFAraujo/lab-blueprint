"""Export the dashboard as an offline, read-only HTML demonstration."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fieldops.ui import render_app_html


def build():
    state = {key: [] for key in (
        "alerts audit devices infra orders queue recent_runs reports_list schedules workflows"
    ).split()}
    state.update(open_orders_count=0, enabled_schedules_count=0, running_count=0)
    state["coverage"] = dict(eligible_installed=1, catalog_entries=1, callable_adapters=1,
                             callable_percent=100, validated_adapters=1, coverage_percent=100,
                             gate="PASS", not_installed=[], installed=[
                                 dict(id="lsblk", category="Armazenamento", installed=True,
                                      quality_state="VALIDATED", workflow_id="inventario-demo",
                                      evidence_ref="Exemplo")])
    state["workflows"] = [dict(id="inventario-demo", name="Inventário de armazenamento",
                               description="Consultar discos e partições do equipamento.",
                               risk="Somente leitura", timeout_per_step_s=20, tools=["lsblk"])]
    state["devices"] = [dict(device_id="DEMO-01", device_type="Notebook", manufacturer="Exemplo",
                             model="Notebook de bancada", serial_ref="DEMO", created_at="2026-12-04")]
    state["infra"] = [dict(node_name="Bancada demonstrativa", role="Diagnóstico", endpoint="localhost",
                          status="ONLINE", latency_ms=1, details="Dado fictício", checked_at="2026-12-04")]
    html = render_app_html()
    start = html.index("async function api(")
    end = html.index("function buildNav()", start)
    html = html[:start] + """async function api(url, method='GET'){
      if(method==='GET' && url==='/api/overview') return DEMO;
      throw new Error('Ação disponível na instalação local do FieldOps.');
    }
    const DEMO = """ + json.dumps(state) + ";\n" + html[end:]
    html = html.replace("setInterval(refresh, 15000);", "")
    html = "\n".join(line for line in html.splitlines() if "fonts.googleapis.com" not in line)
    html = html.replace('<main class="content"', '<div style="padding:8px 20px;color:var(--cyan)">'
                        'Demonstração · Dados fictícios · Somente leitura '
                        ' · <a style="color:inherit" download="idt-fieldops.html" href="#" onclick="this.href=location.pathname">'
                        'Baixar HTML</a></div><main class="content"')
    return html.replace('<head>', '<head><meta http-equiv="Content-Security-Policy" '
                        'content="connect-src \'none\'; object-src \'none\'; base-uri \'none\'">')


if __name__ == "__main__":
    sys.stdout.write(build())
