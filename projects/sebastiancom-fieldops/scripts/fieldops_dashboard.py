#!/usr/bin/env python3
"""Read-only local FieldOps dashboard; binds to loopback only."""
from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fieldops_core import WORKFLOWS, coverage, recent_adapter_runs, recent_runs  # noqa: E402

HTML = r"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#0b0f19"><title>SebastianCom FieldOps</title>
<style>
:root{--bg:#0b0f19;--panel:#121a27;--line:#263346;--muted:#94a0b2;--text:#f6f8fb;--red:#c5162e;--blue:#62a8ff;--green:#49c79a;--amber:#e6ae56}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 72% 4%,#2c1826 0,transparent 34%),var(--bg);color:var(--text);font:14px Inter,ui-sans-serif,system-ui,sans-serif}.wrap{max-width:1360px;margin:auto;padding:26px 34px}.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:28px}.brand{display:flex;gap:12px;align-items:center}.mark{width:42px;height:42px;border-radius:12px;display:grid;place-items:center;background:linear-gradient(135deg,#ef5c74,#87152d);font-weight:900;box-shadow:0 10px 30px #c5162e40}.brand b{display:block;font-size:14px;letter-spacing:.2px}.brand small,.eyebrow{font-size:9px;letter-spacing:1.8px;color:var(--muted)}.local{padding:8px 12px;border-radius:30px;background:#11251f;color:#83dfbd;border:1px solid #285c4d;font-size:10px;letter-spacing:1px}.hero{background:linear-gradient(112deg,#171e2c,#2a1521);border:1px solid #492638;border-radius:18px;padding:30px 34px;display:flex;justify-content:space-between;align-items:center;overflow:hidden;position:relative}.hero h1{font-size:clamp(26px,4vw,42px);line-height:1.1;margin:12px 0;letter-spacing:-1.8px}.hero h1 em{font-style:normal;color:#ff7185}.hero p{color:#b8bdc9;max-width:620px;line-height:1.7;font-size:13px}.orb{width:190px;height:190px;border:1px solid #d65c7850;border-radius:50%;display:grid;place-items:center;margin-right:7%;box-shadow:0 0 80px #bd315333,inset 0 0 40px #c5162e20}.orb span{width:76px;height:76px;border-radius:22px;display:grid;place-items:center;background:linear-gradient(135deg,#ef5c74,#81152b);font-weight:900;font-size:22px;transform:rotate(45deg);box-shadow:0 0 45px #e23a4f66}.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:13px;margin:18px 0 30px}.card{background:linear-gradient(145deg,#141e2b,#111824);border:1px solid var(--line);border-radius:13px;padding:17px;min-height:112px}.label{font-size:10px;color:var(--muted)}.value{font-size:29px;font-weight:800;letter-spacing:-1px;margin:9px 0 3px}.hint{font-size:9px;color:#718096}.section{display:flex;justify-content:space-between;align-items:end;margin:25px 0 12px}.section h2{font-size:18px;margin:5px 0}.note{font-size:10px;color:var(--muted)}.panel{background:var(--panel);border:1px solid var(--line);border-radius:13px;padding:19px;margin-bottom:20px}.bar{height:8px;border-radius:10px;background:#2b3545;overflow:hidden;margin:14px 0}.bar span{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--red),#fa7285);transition:width .35s}.rows{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.flow{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:17px}.flow .symbol{font-size:22px;color:#fb7186}.flow h3{font-size:13px;margin:12px 0 6px}.flow p{font-size:11px;line-height:1.6;color:var(--muted);min-height:34px}.tag{font-size:8px;letter-spacing:1px;color:#72d7b3;background:#173127;padding:5px 7px;border-radius:4px;border:1px solid #275642}.pill{font-size:9px;padding:3px 7px;border-radius:4px;font-weight:700}.p-ok{background:#173127;color:#72d7b3}.p-warn{background:#342613;color:#e6ae56}.p-fail{background:#3a1720;color:#fb7186}.table{width:100%;border-collapse:collapse;font-size:11px}.table th,.table td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line)}.table th{font-size:9px;letter-spacing:1px;color:var(--muted);font-weight:600}.empty{text-align:center;color:var(--muted);padding:28px!important}footer{display:flex;justify-content:space-between;color:#657187;font-size:9px;letter-spacing:1.4px;margin-top:26px;padding-top:18px;border-top:1px solid #202b3b}
@media(max-width:900px){.grid{grid-template-columns:repeat(2,1fr)}.orb{margin-right:0;width:135px;height:135px}.rows{grid-template-columns:1fr}}@media(max-width:600px){.wrap{padding:17px}.hero{padding:22px}.orb{display:none}.grid{gap:8px}.card{padding:13px}.value{font-size:24px}.top{margin-bottom:17px}}
</style></head><body><main class="wrap">
<header class="top"><div class="brand"><span class="mark">SC</span><div><b>SebastianCom FieldOps</b><small>TECHNICAL INTELLIGENCE PLATFORM</small></div></div><span class="local">● LOCAL-FIRST</span></header>
<section class="hero"><div><div class="eyebrow">SEBASTIANCOM LABS / COMMAND CENTER</div><h1>Diagnóstico preciso.<br><em>Decisões com evidência.</em></h1><p>Central de diagnóstico, ferramentas Kali, segurança defensiva e operações de assistência técnica. Métricas separadas entre ferramentas instaladas, invocáveis e integrações funcionais validadas.</p></div><div class="orb"><span>SC</span></div></section>
<section class="grid">
<article class="card"><div class="label">A. Instaladas elegíveis</div><div class="value" id="installed">—</div><div class="hint">Detectadas neste Kali</div></article>
<article class="card"><div class="label">B. Invocações verificadas</div><div class="value" id="callable">—</div><div class="hint" id="callablePct">CALLABLE + FUNCTIONAL</div></article>
<article class="card"><div class="label">C. Funcionais validadas</div><div class="value" id="validated">—</div><div class="bar"><span id="bar"></span></div><div class="hint" id="coverage">—</div></article>
<article class="card"><div class="label">Gate 40% (Funcionais)</div><div class="value" id="gate" style="font-size:19px">PENDENTE</div><div class="hint" id="required">Inventário ainda não executado</div></article>
</section>
<div class="section"><div><div class="eyebrow">CATEGORIAS</div><h2>Inventário por categoria</h2></div><span class="note">VALIDATED vs CALLABLE vs DETECTED</span></div>
<section class="panel"><table class="table"><thead><tr><th>CATEGORIA</th><th>INSTALADAS</th><th>FUNCIONAIS (VALIDATED)</th><th>APENAS CALLABLE</th><th>BLOQUEADAS</th><th>AGUARDANDO</th></tr></thead><tbody id="cats"><tr><td colspan="6" class="empty">Carregando...</td></tr></tbody></table></section>
<div class="section"><div><div class="eyebrow">WORKFLOWS</div><h2>Fluxos disponíveis</h2></div><span class="note">Perfis fixos · somente leitura</span></div>
<section class="rows" id="flows"></section>
<div class="section"><div><div class="eyebrow">ADAPTERS</div><h2>Histórico individual de adaptadores</h2></div></div>
<section class="panel"><table class="table"><thead><tr><th>FERRAMENTA</th><th>ESTADO</th><th>WORKFLOW</th><th>DURAÇÃO</th><th>EVIDÊNCIA</th></tr></thead><tbody id="adapters"><tr><td colspan="5" class="empty">Nenhum adaptador registrado.</td></tr></tbody></table></section>
<div class="section"><div><div class="eyebrow">AUDIT TRAIL</div><h2>Execuções recentes de workflows</h2></div></div>
<section class="panel"><table class="table"><thead><tr><th>FLUXO</th><th>DATA / HORA</th><th>DURAÇÃO</th><th>ESTADO</th></tr></thead><tbody id="runs"><tr><td colspan="4" class="empty">Nenhuma execução registrada.</td></tr></tbody></table></section>
<footer><span>SEBASTIANCOM FIELDOPS · V0.2</span><span>ENGINEERED FOR THE FIELD</span></footer>
</main><script>
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const badge=s=>s==='VALIDATED'?'p-ok':(s==='CALLABLE'?'p-warn':'p-fail');
async function refresh(){try{const r=await fetch('/api/overview',{cache:'no-store'});const d=await r.json();const c=d.coverage;
document.getElementById('installed').textContent=c.eligible_installed;
document.getElementById('callable').textContent=c.callable_adapters;
document.getElementById('callablePct').textContent=c.callable_percent+'% invocáveis';
document.getElementById('validated').textContent=c.validated_adapters;
document.getElementById('coverage').textContent=c.coverage_percent+'% integração funcional';
document.getElementById('bar').style.width=Math.min(c.coverage_percent,100)+'%';
document.getElementById('gate').textContent=c.gate==='PASS'?'APROVADO':'PENDENTE';
document.getElementById('required').textContent='Mínimo '+c.required_validated_adapters+' funcionais validadas';
const cats=c.categories||{};
document.getElementById('cats').innerHTML=Object.entries(cats).map(([k,v])=>'<tr><td><b>'+esc(k)+'</b></td><td>'+v.installed+'</td><td><span class="pill p-ok">'+v.validated+'</span></td><td><span class="pill p-warn">'+v.callable+'</span></td><td><span class="pill p-fail">'+v.blocked+'</span></td><td>'+v.detected+'</td></tr>').join('')||'<tr><td colspan="6" class="empty">Sem dados</td></tr>';
if(d.workflows){document.getElementById('flows').innerHTML=d.workflows.map(w=>'<article class="flow"><div class="symbol">⌘</div><h3>'+esc(w.name)+'</h3><p>'+esc(w.description)+'</p><span class="tag">'+esc(w.mode.toUpperCase())+' · '+w.tool_count+' TOOLS</span></article>').join('');}
const ad=d.recent_adapters||[];
document.getElementById('adapters').innerHTML=ad.length?ad.map(a=>'<tr><td><b>'+esc(a.tool_id)+'</b></td><td><span class="pill '+badge(a.quality_state)+'">'+esc(a.quality_state)+'</span></td><td>'+esc(a.workflow_id)+'</td><td>'+Number(a.duration_seconds).toFixed(3)+'s</td><td>'+esc(a.evidence_ref)+'</td></tr>').join(''):'<tr><td colspan="5" class="empty">Sem execuções individuais.</td></tr>';
const tbody=document.getElementById('runs');tbody.innerHTML=d.recent_runs.length?d.recent_runs.map(x=>'<tr><td>'+esc(x.workflow_id)+'</td><td>'+esc(x.started_at)+'</td><td>'+Number(x.duration_seconds).toFixed(2)+'s</td><td>'+esc(x.status)+'</td></tr>').join(''):'<tr><td colspan="4" class="empty">Nenhuma execução registrada.</td></tr>';
}catch(e){document.getElementById('gate').textContent='OFFLINE';}}
refresh();setInterval(refresh,15000);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            body = HTML.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
        elif path == "/api/overview":
            body = json.dumps({
                "coverage": coverage(),
                "recent_runs": recent_runs(10),
                "recent_adapters": recent_adapter_runs(25),
                "workflows": [
                    {
                        "id": k,
                        "name": v["name"],
                        "description": v["description"],
                        "mode": v["mode"],
                        "tool_count": len(v["commands"]),
                    }
                    for k, v in WORKFLOWS.items()
                ],
            }, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
        else:
            body = b'{"error":"not_found"}'
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("[FieldOps HTTP] " + fmt % args)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 8787), Handler)
    print("SebastianCom FieldOps dashboard: http://127.0.0.1:8787")
    print("Read-only dashboard bound to loopback only. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping FieldOps dashboard.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
