"""IDT FieldOps Web UI — Inteligência do Topo identity (Sora + JetBrains Mono, #05080d / #0077ed / #35c7df)."""
from __future__ import annotations

_IDT_SVG_LOGO = """<svg viewBox="0 0 36 36" width="36" height="36" fill="none" aria-hidden="true">
  <defs><linearGradient id="idtG" x1="0" y1="0" x2="36" y2="36" gradientUnits="userSpaceOnUse"><stop stop-color="#0077ed"/><stop offset="1" stop-color="#35c7df"/></linearGradient></defs>
  <rect width="36" height="36" rx="10" fill="url(#idtG)"/>
  <path d="M8 25L18 9L28 25H23.2L18 16.5L12.8 25H8Z" fill="#f8fafc"/>
  <circle cx="18" cy="24" r="2.3" fill="#35c7df"/>
</svg>"""

_LOGIN_HTML = r"""<!doctype html>
<html lang="pt-BR" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#05080d">
<title>IDT FieldOps · Acesso Autenticado</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Sora:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}
body{margin:0;min-height:100vh;display:grid;place-items:center;background:radial-gradient(ellipse at 50% 0%,#0b1e36 0%,#05080d 65%);color:#f8fafc;font:14px 'Sora',-apple-system,BlinkMacSystemFont,sans-serif;padding:20px}
.box{width:100%;max-width:410px;background:rgba(11,18,30,0.88);border:1px solid rgba(53,199,223,0.36);border-radius:16px;padding:28px;box-shadow:0 20px 60px rgba(0,0,0,0.6)}
.head{display:flex;align-items:center;gap:12px;margin-bottom:18px}
h1{font-size:18px;margin:0} p{font-size:12px;color:#94a3b8;line-height:1.6;margin:0 0 18px}
input{width:100%;padding:11px 12px;border-radius:10px;border:1px solid rgba(255,255,255,0.14);background:#05080d;color:#f8fafc;font:13px 'JetBrains Mono',monospace;margin-bottom:12px}
button{width:100%;padding:11px;border:0;border-radius:10px;background:linear-gradient(135deg,#0077ed 0%,#35c7df 100%);color:#fff;font:700 13px 'Sora',sans-serif;cursor:pointer}
.err{color:#f87171;font-size:12px;margin-top:10px;min-height:18px}
</style>
</head>
<body>
<div class="box">
  <div class="head">__LOGO__<div><h1>IDT FieldOps</h1><small style="color:#35c7df;font-size:10px;letter-spacing:1.2px">INTELIGÊNCIA DO TOPO · ACESSO PRIVADO</small></div></div>
  <p>Este painel operacional exige autenticação via token de acesso (<code>FIELDOPS_ACCESS_TOKEN</code>).</p>
  <form id="lf">
    <input id="tok" type="password" placeholder="Cole seu token de acesso" required autofocus>
    <button type="submit">Entrar no IDT Command Center</button>
  </form>
  <div class="err" id="err"></div>
</div>
<script>
document.getElementById('lf').onsubmit = async (e) => {
  e.preventDefault();
  const r = await fetch('/api/auth/login', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({token: document.getElementById('tok').value})});
  if(r.ok){ location.reload(); } else { const d=await r.json(); document.getElementById('err').textContent = d.error || 'Token inválido'; }
};
</script>
</body>
</html>
""".replace("__LOGO__", _IDT_SVG_LOGO)

_APP_HTML = r"""<!doctype html>
<html lang="pt-BR" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#05080d">
<title>IDT FieldOps · Inteligência do Topo</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Sora:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#05080d;--surface:rgba(11,18,30,0.92);--panel:#0e1726;--line:rgba(255,255,255,0.11);
  --line-cyan:rgba(53,199,223,0.36);
  --text:#f8fafc;--muted:#94a3b8;--accent:#0077ed;--cyan:#35c7df;--grad:linear-gradient(135deg,#0077ed 0%,#35c7df 100%);
  --accent-soft:rgba(0,119,237,0.18);
  --ok:#10b981;--ok-bg:rgba(16,185,129,0.16);--warn:#f59e0b;--warn-bg:rgba(245,158,11,0.16);--fail:#ef4444;--fail-bg:rgba(239,68,68,0.16);
  --input:#070c14;
  --font:'Sora',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
  --mono:'JetBrains Mono',ui-monospace,monospace;
}
html[data-theme="light"]{
  --bg:#f6f7f1;--surface:#ffffff;--panel:#ffffff;--line:#dce2d6;--line-cyan:#93c5fd;
  --text:#0b121e;--muted:#475569;--accent:#0077ed;--cyan:#0284c7;--grad:linear-gradient(135deg,#0077ed 0%,#0ea5e9 100%);
  --accent-soft:rgba(0,119,237,0.10);
  --ok:#15803d;--ok-bg:#dcfce7;--warn:#b45309;--warn-bg:#fef3c7;--fail:#b91c1c;--fail-bg:#fee2e2;
  --input:#f8fafc;
}
*{box-sizing:border-box}
body{margin:0;background:radial-gradient(ellipse at 75% 0%,rgba(0,119,237,0.14),transparent 42%),var(--bg);color:var(--text);font:14px/1.5 var(--font);display:flex;min-height:100vh;-webkit-font-smoothing:antialiased}
code,pre{font-family:var(--mono)}
button,input,select,textarea{font:inherit;color:inherit}
.sidebar{width:262px;flex-shrink:0;background:var(--surface);backdrop-filter:blur(18px);border-right:1px solid var(--line);display:flex;flex-direction:column;transition:width .2s,transform .2s;z-index:30}
.sidebar.collapsed{width:68px}
.sidebar.collapsed .nav-label,.sidebar.collapsed .brand-text{display:none}
.brand{display:flex;align-items:center;gap:11px;padding:15px 16px;border-bottom:1px solid var(--line)}
.brand-text b{display:block;font-size:14px;letter-spacing:-0.2px}
.brand-text small{font-size:9px;color:var(--cyan);letter-spacing:1.3px;font-weight:700}
nav{padding:10px 8px;flex:1;overflow-y:auto;display:flex;flex-direction:column;gap:4px}
.nav-btn{display:flex;align-items:center;gap:10px;width:100%;padding:9px 12px;border:0;border-radius:9px;background:transparent;color:var(--muted);cursor:pointer;text-align:left;font-size:12.5px}
.nav-btn:hover,.nav-btn:focus-visible{background:var(--accent-soft);color:var(--text);outline:none}
.nav-btn.active{background:var(--grad);color:#fff;font-weight:600;box-shadow:0 6px 20px rgba(0,119,237,0.28)}
.nav-btn svg{width:17px;height:17px;flex-shrink:0}
.main{flex:1;display:flex;flex-direction:column;min-width:0}
.topbar{height:58px;background:var(--surface);backdrop-filter:blur(18px);border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;padding:0 18px;gap:12px;position:sticky;top:0;z-index:20}
.top-left{display:flex;align-items:center;gap:12px;min-width:0}
.icon-btn{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:6px 10px;cursor:pointer;display:inline-flex;align-items:center;gap:6px;font-size:12px}
.icon-btn:hover{border-color:var(--cyan)}
.crumbs{font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.crumbs strong{color:var(--text)}
.top-right{display:flex;align-items:center;gap:8px}
.search{background:var(--input);border:1px solid var(--line);border-radius:8px;padding:6px 10px;width:200px;font-size:12px}
.pill{padding:3px 9px;border-radius:999px;font-size:10.5px;font-weight:700;display:inline-block}
.ok{background:var(--ok-bg);color:var(--ok)} .warn{background:var(--warn-bg);color:var(--warn)} .fail{background:var(--fail-bg);color:var(--fail)} .muted{background:var(--line);color:var(--muted)}
.content{padding:20px;max-width:1420px;width:100%;margin:0 auto}
.grid4{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:18px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-bottom:18px}
.grid2{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:18px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px}
.card h3{margin:0 0 8px;font-size:14px}
.kpi-val{font-size:28px;font-weight:800;margin:6px 0;letter-spacing:-0.8px}
.kpi-lbl{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.8px}
.bar{height:8px;border-radius:8px;background:var(--line);overflow:hidden;margin:8px 0}
.bar span{display:block;height:100%;background:var(--grad);transition:width .3s}
.btn{background:var(--grad);color:#fff;border:0;border-radius:8px;padding:8px 14px;cursor:pointer;font-weight:600;font-size:12px}
.btn.sec{background:var(--panel);color:var(--text);border:1px solid var(--line)}
.btn:disabled{opacity:.45;cursor:not-allowed}
.form-row{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:12px}
.field{background:var(--input);border:1px solid var(--line);border-radius:8px;padding:8px 10px;font-size:13px;flex:1;min-width:160px}
table{width:100%;border-collapse:collapse;font-size:12px}
th,td{padding:10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-size:10px;text-transform:uppercase;letter-spacing:.8px;color:var(--muted)}
pre{margin:0;white-space:pre-wrap;font-size:11px;max-height:160px;overflow:auto;background:var(--input);padding:8px;border-radius:6px;border:1px solid var(--line)}
.toast{position:fixed;bottom:18px;right:18px;background:var(--surface);border:1px solid var(--cyan);padding:10px 16px;border-radius:10px;box-shadow:0 10px 30px #0006;display:none;z-index:50;font-size:13px}
@media(max-width:980px){.grid4,.grid3,.grid2{grid-template-columns:1fr 1fr}.search{width:130px}}
@media(max-width:720px){
  .topbar{height:auto;flex-wrap:wrap;padding:8px 12px;gap:6px}
  .top-right{flex-wrap:wrap;max-width:100%}.sidebar{overflow-y:auto}.card{min-width:0;overflow-x:auto}
  .sidebar{position:fixed;left:0;top:0;bottom:0;transform:translateX(-100%)}
  .sidebar.open{transform:translateX(0)}
  .grid4,.grid3,.grid2{grid-template-columns:1fr}
}
</style>
</head>
<body>
<aside class="sidebar" id="sidebar" aria-label="Navegação Principal">
  <div class="brand">
    __LOGO__
    <div class="brand-text"><b>IDT FieldOps</b><small>INTELIGÊNCIA DO TOPO</small></div>
  </div>
  <nav id="nav"></nav>
</aside>
<div class="main">
  <header class="topbar">
    <div class="top-left">
      <button class="icon-btn" id="toggleSidebar" aria-label="Recolher menu">☰</button>
      <div class="crumbs">IDT FieldOps / <strong id="crumb">IDT Command Center</strong></div>
    </div>
    <div class="top-right">
      <input class="search" id="globalSearch" type="search" placeholder="Filtrar tela..." aria-label="Pesquisar">
      <span class="pill ok" id="sysStatus">IDT TECHNICAL OPS</span>
      <button class="icon-btn" id="notifBtn" title="Ver alertas"></button>
      <button class="icon-btn" id="themeBtn" title="Alternar tema">Tema</button>
      <button class="icon-btn" id="logoutBtn" style="display:none" onclick="doLogout()">Sair</button>
    </div>
  </header>
  <main class="content" id="app"></main>
</div>
<div class="toast" id="toast" role="status"></div>

<script>
const NAV_ITEMS = [
  {id:'command', label:'IDT Command Center', icon:'M3 12l9-9 9 9v9h-6v-6H9v6H3z'},
  {id:'diagnostics', label:'IDT Network & Diag', icon:'M4 6h16M4 12h16M4 18h10'},
  {id:'history', label:'Histórico de execuções', icon:'M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z'},
  {id:'servicedesk', label:'IDT Service Desk', icon:'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2'},
  {id:'devices', label:'Equipamentos', icon:'M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z'},
  {id:'automation', label:'IDT Automation Center', icon:'M12 6v6l4 2m5-2a9 9 0 11-18 0 9 9 0 0118 0z'},
  {id:'tools', label:'IDT Tools & Integrations', icon:'M14.7 6.3a1 1 0 000 1.4l1.6 1.6a1 1 0 001.4 0l3.77-3.77a6 6 0 01-7.94 7.94l-6.91 6.91a2.12 2.12 0 01-3-3l6.91-6.91a6 6 0 017.94-7.94l-3.76 3.76z'},
  {id:'infra', label:'Infraestrutura', icon:'M5 12h14M5 12a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v4a2 2 0 01-2 2M5 12a2 2 0 00-2 2v4a2 2 0 002 2h14a2 2 0 002-2v-4a2 2 0 00-2-2'},
  {id:'integrations', label:'Conectores Ecossistema', icon:'M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1'},
  {id:'reports', label:'IDT Reports', icon:'M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z'},
  {id:'audit', label:'IDT Audit', icon:'M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z'},
  {id:'settings', label:'Configurações', icon:'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z'}
];

let STATE = null;
let ACTIVE_TAB = location.hash.replace('#','') || 'command';
let LAST_RUN_DETAIL = null;
let TOOL_FILTER_STATE = 'ALL';
let CONNECTORS_STATE = null;

const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const badgeCls = st => ['OK','VALIDATED','ONLINE','OPERATIONAL','PASS','completed','concluida','entregue'].includes(st) ? 'ok' :
  (['CALLABLE','ATTENTION','CONFIGURED','CONFIGURED_AUTH_REQUIRED','em_diagnostico','aguardando_aprovacao','em_execucao','queued','running'].includes(st) ? 'warn' :
  (['BLOCKED','ERROR','FAILED','OFFLINE','DEGRADED','failed','cancelled'].includes(st) ? 'fail' : 'muted'));

function toast(msg){const t=document.getElementById('toast');t.textContent=msg;t.style.display='block';setTimeout(()=>t.style.display='none',3500);}

async function api(url, method='GET', body=null){
  const opts={method, headers:{'Content-Type':'application/json'}};
  if(body!==null) opts.body=JSON.stringify(body);
  const r=await fetch(url, opts);
  if(r.status===401){ location.reload(); return; }
  const d=await r.json();
  if(!r.ok) throw new Error(d.error || ('HTTP '+r.status));
  return d;
}

function buildNav(){
  const nav=document.getElementById('nav');
  nav.innerHTML=NAV_ITEMS.map(it=>`
    <button class="nav-btn ${it.id===ACTIVE_TAB?'active':''}" data-tab="${it.id}">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="${it.icon}"/></svg>
      <span class="nav-label">${it.label}</span>
    </button>`).join('');
  nav.querySelectorAll('.nav-btn').forEach(btn=>btn.onclick=()=>switchTab(btn.dataset.tab));
}

function switchTab(id){
  if(!NAV_ITEMS.some(x=>x.id===id)) id='command';
  ACTIVE_TAB=id; location.hash=id;
  document.getElementById('crumb').textContent=NAV_ITEMS.find(x=>x.id===id).label;
  buildNav(); render();
  if(window.innerWidth<=720) document.getElementById('sidebar').classList.remove('open');
}

function render(){
  if(!STATE) return;
  const q=(document.getElementById('globalSearch').value||'').toLowerCase();
  const c=STATE.coverage;
  document.getElementById('notifBtn').textContent=`Alertas (${STATE.alerts.length})`;
  if(STATE.auth_enabled) document.getElementById('logoutBtn').style.display='inline-flex';
  const app=document.getElementById('app');

  if(ACTIVE_TAB==='command'){
    const infraHtml = STATE.infra.length
      ? STATE.infra.map(n=>`<tr><td><b>${esc(n.node_name)}</b></td><td><span class="pill ${badgeCls(n.status)}">${esc(n.status)}</span></td><td>${n.latency_ms!==null?n.latency_ms+' ms':'—'}</td><td>${esc(n.details)}</td></tr>`).join('')
      : '<tr><td colspan="4">Nenhuma verificação executada ainda. <button class="btn sec" onclick="runInfraCheck()">Verificar agora</button></td></tr>';
    app.innerHTML=`
      <div class="grid4">
        <div class="card"><div class="kpi-lbl">A. Instaladas elegíveis</div><div class="kpi-val">${c.eligible_installed}</div><div class="kpi-lbl">Catálogo ${c.catalog_entries}</div></div>
        <div class="card"><div class="kpi-lbl">B. Invocáveis (CALLABLE+)</div><div class="kpi-val">${c.callable_adapters}</div><div class="kpi-lbl">${c.callable_percent}%</div></div>
        <div class="card"><div class="kpi-lbl">C. Funcionais Validadas</div><div class="kpi-val">${c.validated_adapters}</div><div class="bar"><span style="width:${Math.min(100,c.coverage_percent)}%"></span></div><div class="kpi-lbl">${c.coverage_percent}% · Gate ${c.gate}</div></div>
        <div class="card"><div class="kpi-lbl">SebastianCom · Service Desk</div><div class="kpi-val">${STATE.open_orders_count} OS</div><div class="kpi-lbl">${STATE.enabled_schedules_count} agendamentos · ${STATE.running_count} em execução</div></div>
      </div>
      <div class="grid2">
        <div class="card">
          <h3>Atalhos IDT Technical Operations</h3>
          <div class="form-row">
            <button class="btn" onclick="switchTab('diagnostics')">Executar Diagnóstico</button>
            <button class="btn sec" onclick="switchTab('servicedesk')">IDT Service Desk</button>
            <button class="btn sec" onclick="switchTab('automation')">IDT Automation Center</button>
            <button class="btn sec" onclick="runInfraCheck()">Verificar Infra</button>
          </div>
          <h3>Últimas Execuções</h3>
          <table><thead><tr><th>Workflow</th><th>Status</th><th>Duração</th><th>OS</th></tr></thead><tbody>
            ${STATE.recent_runs.slice(0,6).map(r=>`<tr><td>${esc(r.workflow_id)}</td><td><span class="pill ${badgeCls(r.status)}">${esc(r.status)}</span></td><td>${r.duration_seconds}s</td><td>${esc(r.os_number||'—')}</td></tr>`).join('') || '<tr><td colspan="4">Sem execuções.</td></tr>'}
          </tbody></table>
        </div>
        <div class="card">
          <h3>Estado Verificado dos Nós & Serviços</h3>
          <table><thead><tr><th>Nó / Serviço</th><th>Estado</th><th>Latência</th><th>Detalhe</th></tr></thead><tbody>${infraHtml}</tbody></table>
        </div>
      </div>`;
  }

  else if(ACTIVE_TAB==='diagnostics'){
    const osOpts = ['<option value="">Sem OS vinculada (avulso)</option>']
      .concat(STATE.orders.map(o=>`<option value="${esc(o.os_number)}">${esc(o.os_number)} — ${esc(o.manufacturer)} ${esc(o.model)}</option>`)).join('');
    const wfs = STATE.workflows.filter(w=>!q || w.name.toLowerCase().includes(q) || w.id.toLowerCase().includes(q));
    app.innerHTML=`
      <div class="card" style="margin-bottom:16px">
        <h3>IDT Network Operations & Diagnósticos — Vincular OS (SebastianCom)</h3>
        <select class="field" id="diagOsSelect">${osOpts}</select>
      </div>
      <div class="grid3">
        ${wfs.map(w=>`
          <div class="card">
            <h3>${esc(w.name)}</h3>
            <p style="font-size:12px;color:var(--muted)">${esc(w.description)}</p>
            <p style="font-size:11px"><b>Risco:</b> ${esc(w.risk)} · <b>Timeout:</b> ${w.timeout_per_step_s}s/passo</p>
            <p style="font-size:11px"><b>Ferramentas:</b> <code>${esc(w.tools.join(', '))}</code></p>
            <button class="btn" onclick="execWorkflow('${esc(w.id)}')">Executar agora</button>
          </div>`).join('')}
      </div>
      ${LAST_RUN_DETAIL ? `
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
            <h3>Resultado: ${esc(LAST_RUN_DETAIL.workflow_id)} (${esc(LAST_RUN_DETAIL.run_id)})</h3>
            <button class="btn" onclick="genReport('${esc(LAST_RUN_DETAIL.run_id)}','${esc(LAST_RUN_DETAIL.os_number||'')}')">Gerar Laudo HTML</button>
          </div>
          <table><thead><tr><th>Comando</th><th>Status</th><th>Duração</th><th>Saída</th></tr></thead><tbody>
            ${LAST_RUN_DETAIL.steps.map(s=>`<tr><td><code>${esc((s.argv||[]).join(' '))}</code></td><td><span class="pill ${badgeCls(s.status)}">${esc(s.status)}</span></td><td>${s.duration_seconds||0}s</td><td><pre>${esc((s.stdout||s.stderr||'').slice(0,400))}</pre></td></tr>`).join('')}
          </tbody></table>
        </div>`:''}`;
  }

  else if(ACTIVE_TAB==='history'){
    const runs = STATE.recent_runs.filter(r=>!q || r.workflow_id.toLowerCase().includes(q) || r.run_id.includes(q));
    app.innerHTML=`
      <div class="card">
        <h3>Histórico Completo de Execuções</h3>
        <table><thead><tr><th>Run ID</th><th>Workflow</th><th>OS</th><th>Data UTC</th><th>Duração</th><th>Estado</th><th>Ações</th></tr></thead><tbody>
          ${runs.map(r=>`<tr><td><code>${esc(r.run_id.slice(0,8))}</code></td><td>${esc(r.workflow_id)}</td><td>${esc(r.os_number||'—')}</td><td>${esc(r.started_at)}</td><td>${r.duration_seconds}s</td><td><span class="pill ${badgeCls(r.status)}">${esc(r.status)}</span></td><td><button class="btn sec" onclick="inspectRun('${esc(r.run_id)}')">Inspecionar</button> <button class="btn" onclick="genReport('${esc(r.run_id)}','${esc(r.os_number||'')}')">Laudo</button></td></tr>`).join('') || '<tr><td colspan="7">Sem registros.</td></tr>'}
        </tbody></table>
      </div>`;
  }

  else if(ACTIVE_TAB==='servicedesk'){
    const devOpts = STATE.devices.map(d=>`<option value="${esc(d.device_id)}">${esc(d.device_id)} — ${esc(d.manufacturer)} ${esc(d.model)}</option>`).join('');
    const orders = STATE.orders.filter(o=>!q || o.os_number.toLowerCase().includes(q) || o.client_ref.toLowerCase().includes(q));
    app.innerHTML=`
      <div class="card" style="margin-bottom:16px">
        <h3>IDT Service Desk (Unidade SebastianCom) — Nova Ordem de Serviço</h3>
        <div class="form-row">
          <select class="field" id="osDev">${devOpts || '<option value="">Cadastre um equipamento primeiro</option>'}</select>
          <input class="field" id="osClient" placeholder="Referência do cliente (sem CPF)">
          <input class="field" id="osIssue" placeholder="Problema relatado">
          <label style="display:flex;align-items:center;gap:6px;font-size:12px"><input type="checkbox" id="osConsent"> Consentimento</label>
          <button class="btn" ${STATE.devices.length?'':'disabled'} onclick="createOs()">Abrir OS</button>
        </div>
      </div>
      <div class="card">
        <h3>Ordens de Serviço (${orders.length})</h3>
        <table><thead><tr><th>OS</th><th>Equipamento</th><th>Cliente Ref</th><th>Queixa</th><th>Status</th><th>Último Run</th><th>Atualizar</th></tr></thead><tbody>
          ${orders.map(o=>`<tr>
            <td><b>${esc(o.os_number)}</b></td>
            <td>${esc(o.manufacturer)} ${esc(o.model)}</td>
            <td>${esc(o.client_ref)}</td>
            <td>${esc(o.reported_issue)}</td>
            <td><span class="pill ${badgeCls(o.status)}">${esc(o.status)}</span></td>
            <td>${o.last_run_id?`<code>${esc(o.last_run_id.slice(0,8))}</code>`:'—'}</td>
            <td>
              <select class="field" id="st_${esc(o.os_number)}" style="min-width:130px;padding:4px">
                ${['aberta','em_diagnostico','aguardando_aprovacao','em_execucao','concluida','entregue'].map(st=>`<option value="${st}" ${o.status===st?'selected':''}>${st}</option>`).join('')}
              </select>
              <button class="btn sec" onclick="saveOsStatus('${esc(o.os_number)}')">Salvar</button>
            </td>
          </tr>`).join('') || '<tr><td colspan="7">Nenhuma OS aberta.</td></tr>'}
        </tbody></table>
      </div>`;
  }

  else if(ACTIVE_TAB==='devices'){
    const devs = STATE.devices.filter(d=>!q || d.model.toLowerCase().includes(q) || d.manufacturer.toLowerCase().includes(q));
    app.innerHTML=`
      <div class="card" style="margin-bottom:16px">
        <h3>Cadastrar Equipamento</h3>
        <div class="form-row">
          <input class="field" id="devType" placeholder="Tipo (Notebook, Desktop, Servidor)">
          <input class="field" id="devMfg" placeholder="Fabricante (Dell, Acer, Lenovo)">
          <input class="field" id="devModel" placeholder="Modelo">
          <input class="field" id="devSerial" placeholder="Serial / Tag (opcional)">
          <button class="btn" onclick="createDevice()">Cadastrar</button>
        </div>
      </div>
      <div class="card">
        <h3>Equipamentos Registrados (${devs.length})</h3>
        <table><thead><tr><th>ID</th><th>Tipo</th><th>Fabricante</th><th>Modelo</th><th>Ref/Serial</th><th>Criado em</th></tr></thead><tbody>
          ${devs.map(d=>`<tr><td><b>${esc(d.device_id)}</b></td><td>${esc(d.device_type)}</td><td>${esc(d.manufacturer)}</td><td>${esc(d.model)}</td><td>${esc(d.serial_ref||'—')}</td><td>${esc(d.created_at)}</td></tr>`).join('') || '<tr><td colspan="6">Nenhum equipamento cadastrado.</td></tr>'}
        </tbody></table>
      </div>`;
  }

  else if(ACTIVE_TAB==='automation'){
    const wfOpts = STATE.workflows.map(w=>`<option value="${esc(w.id)}">${esc(w.id)} — ${esc(w.name)}</option>`).join('');
    app.innerHTML=`
      <div class="card" style="margin-bottom:16px">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
          <h3>IDT Automation Center — Agendamento Persistente</h3>
          <button class="btn sec" onclick="runSchedulerTick()">Executar Tick da Fila Agora</button>
        </div>
        <div class="form-row">
          <select class="field" id="schWf">${wfOpts}</select>
          <select class="field" id="schRec"><option value="interval">interval</option><option value="daily">daily</option><option value="weekly">weekly</option></select>
          <input class="field" id="schInt" type="number" min="1" value="60" placeholder="Intervalo (min)">
          <input class="field" id="schStart" value="00:00" placeholder="Início HH:MM">
          <input class="field" id="schEnd" value="23:59" placeholder="Fim HH:MM">
          <label style="display:flex;align-items:center;gap:6px;font-size:12px"><input type="checkbox" id="schNow" checked> Imediato</label>
          <button class="btn" onclick="createSchedule()">Agendar</button>
        </div>
      </div>
      <div class="grid2">
        <div class="card">
          <h3>Agendamentos (${STATE.schedules.length})</h3>
          <table><thead><tr><th>ID</th><th>Workflow</th><th>Recorrência</th><th>Janela</th><th>Estado</th><th>Ações</th></tr></thead><tbody>
            ${STATE.schedules.map(s=>`<tr><td><b>${esc(s.job_id)}</b></td><td>${esc(s.workflow_id)}</td><td>${esc(s.recurrence)} (${s.interval_minutes}m)</td><td>${esc(s.window_start)}-${esc(s.window_end)}</td><td><span class="pill ${s.enabled?'ok':'warn'}">${s.enabled?'ATIVO':'PAUSADO'}</span></td><td><button class="btn sec" onclick="toggleSchedule('${esc(s.job_id)}',${!s.enabled})">${s.enabled?'Pausar':'Retomar'}</button> <button class="btn sec" onclick="deleteSchedule('${esc(s.job_id)}')">Remover</button></td></tr>`).join('') || '<tr><td colspan="6">Nenhum agendamento.</td></tr>'}
          </tbody></table>
        </div>
        <div class="card">
          <h3>Fila de Tarefas (${STATE.queue.length})</h3>
          <table><thead><tr><th>Task</th><th>Workflow</th><th>Status</th><th>Tentativas</th><th>Ação</th></tr></thead><tbody>
            ${STATE.queue.map(t=>`<tr><td><b>${esc(t.task_id)}</b></td><td>${esc(t.workflow_id)}</td><td><span class="pill ${badgeCls(t.status)}">${esc(t.status)}</span></td><td>${t.attempts}</td><td>${t.status==='queued'?`<button class="btn sec" onclick="cancelTask('${esc(t.task_id)}')">Cancelar</button>`:'—'}</td></tr>`).join('') || '<tr><td colspan="5">Fila vazia.</td></tr>'}
          </tbody></table>
        </div>
      </div>`;
  }

  else if(ACTIVE_TAB==='tools'){
    const tools = [...c.installed, ...c.not_installed].filter(t=>{
      if(TOOL_FILTER_STATE!=='ALL' && t.quality_state!==TOOL_FILTER_STATE) return false;
      if(q && !t.id.toLowerCase().includes(q) && !t.category.toLowerCase().includes(q)) return false;
      return true;
    });
    app.innerHTML=`
      <div class="card" style="margin-bottom:16px">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
          <div><h3>IDT Tools & Integrations — Cobertura Real: ${c.validated_adapters}/${c.eligible_installed} (${c.coverage_percent}%)</h3><span class="pill ${badgeCls(c.gate)}">GATE 40%: ${esc(c.gate)}</span></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            ${['ALL','VALIDATED','CALLABLE','DETECTED','BLOCKED','NOT_TESTED'].map(st=>`<button class="btn ${TOOL_FILTER_STATE===st?'':'sec'}" onclick="setToolFilter('${st}')">${st}</button>`).join('')}
            <button class="btn" onclick="runToolsAudit()">Reauditar Adaptadores</button>
          </div>
        </div>
      </div>
      <div class="card">
        <table><thead><tr><th>ID</th><th>Categoria</th><th>Instalada</th><th>Estado</th><th>Workflow</th><th>Evidência</th></tr></thead><tbody>
          ${tools.map(t=>`<tr><td><b>${esc(t.id)}</b></td><td>${esc(t.category)}</td><td>${t.installed?'Sim':'Não'}</td><td><span class="pill ${badgeCls(t.quality_state)}">${esc(t.quality_state)}</span></td><td>${esc(t.workflow_id||'—')}</td><td>${esc(t.evidence_ref||'—')}</td></tr>`).join('')}
        </tbody></table>
      </div>`;
  }

  else if(ACTIVE_TAB==='infra'){
    app.innerHTML=`
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
          <h3>Saúde dos Nós e Infraestrutura (Verificação Real)</h3>
          <button class="btn" onclick="runInfraCheck()">Executar Verificação Agora</button>
        </div>
        <table><thead><tr><th>Nó / Serviço</th><th>Papel</th><th>Endpoint</th><th>Estado</th><th>Latência</th><th>Detalhes</th><th>Verificado em</th></tr></thead><tbody>
          ${STATE.infra.map(n=>`<tr><td><b>${esc(n.node_name)}</b></td><td>${esc(n.role)}</td><td><code>${esc(n.endpoint)}</code></td><td><span class="pill ${badgeCls(n.status)}">${esc(n.status)}</span></td><td>${n.latency_ms!==null?n.latency_ms+' ms':'—'}</td><td>${esc(n.details)}</td><td>${esc(n.checked_at)}</td></tr>`).join('') || '<tr><td colspan="7">Clique em "Executar Verificação Agora" para testar nós reais.</td></tr>'}
        </tbody></table>
      </div>`;
  }

  else if(ACTIVE_TAB==='integrations'){
    const list = CONNECTORS_STATE || [];
    app.innerHTML=`
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
          <h3>Conectores do Ecossistema IDT (IDT-OS · IDT Atendimento · n8n)</h3>
          <button class="btn" onclick="checkConnectors()">Verificar Conectores Agora</button>
        </div>
        <p style="font-size:12px;color:var(--muted)">Credenciais lidas apenas em runtime via variáveis de ambiente (<code>FIELDOPS_IDTOS_*</code>, <code>FIELDOPS_ATENDIMENTO_*</code>, <code>FIELDOPS_N8N_URL</code>). Envio de WhatsApp permanece desabilitado por padrão.</p>
        <table><thead><tr><th>Serviço</th><th>Estado</th><th>Latência</th><th>Detalhes / Métricas Minimizadas</th></tr></thead><tbody>
          ${list.map(c=>`<tr><td><b>${esc(c.service)}</b></td><td><span class="pill ${badgeCls(c.status)}">${esc(c.status)}</span></td><td>${c.latency_ms!=null?c.latency_ms+' ms':'—'}</td><td>${esc(c.details)} ${c.metrics?`<code>${esc(JSON.stringify(c.metrics))}</code>`:''}</td></tr>`).join('') || '<tr><td colspan="4">Clique em "Verificar Conectores Agora" para consultar IDT-OS, IDT Atendimento e n8n.</td></tr>'}
        </tbody></table>
      </div>`;
  }

  else if(ACTIVE_TAB==='reports'){
    app.innerHTML=`
      <div class="grid2">
        <div class="card">
          <h3>IDT Reports — Gerar Laudo Técnico HTML</h3>
          <div class="form-row">
            <select class="field" id="repRun">${STATE.recent_runs.map(r=>`<option value="${esc(r.run_id)}">${esc(r.workflow_id)} — ${esc(r.run_id.slice(0,8))}</option>`).join('')}</select>
            <input class="field" id="repConc" placeholder="Conclusão técnica (opcional)">
            <button class="btn" ${STATE.recent_runs.length?'':'disabled'} onclick="genReportFromForm()">Gerar Laudo</button>
          </div>
        </div>
        <div class="card">
          <h3>Laudos HTML Gerados (${STATE.reports_list.length})</h3>
          <ul>${STATE.reports_list.map(f=>`<li><a href="/reports/${esc(f)}" target="_blank">${esc(f)}</a></li>`).join('') || '<li>Nenhum laudo HTML gerado ainda.</li>'}</ul>
        </div>
      </div>`;
  }

  else if(ACTIVE_TAB==='audit'){
    const evs = STATE.audit.filter(e=>!q || e.event_type.toLowerCase().includes(q) || e.target_id.toLowerCase().includes(q));
    app.innerHTML=`
      <div class="card">
        <h3>IDT Reports & Audit — Trilha Imutável (${evs.length})</h3>
        <table><thead><tr><th>Timestamp UTC</th><th>Ator</th><th>Evento</th><th>Alvo</th><th>Resultado</th><th>Detalhes</th></tr></thead><tbody>
          ${evs.map(e=>`<tr><td>${esc(e.timestamp)}</td><td>${esc(e.actor)}</td><td><b>${esc(e.event_type)}</b></td><td>${esc(e.target_type)}:${esc(e.target_id)}</td><td><span class="pill ${badgeCls(e.result)}">${esc(e.result)}</span></td><td><code>${esc(JSON.stringify(e.details))}</code></td></tr>`).join('') || '<tr><td colspan="6">Sem eventos.</td></tr>'}
        </tbody></table>
      </div>`;
  }

  else if(ACTIVE_TAB==='settings'){
    const curTheme = document.documentElement.getAttribute('data-theme');
    app.innerHTML=`
      <div class="grid2">
        <div class="card">
          <h3>Preferências Visuais (IDT)</h3>
          <p>Tema atual: <b>${esc(curTheme)}</b> · Fonte: <code>Sora / JetBrains Mono</code></p>
          <button class="btn" onclick="toggleTheme()">Alternar Tema Escuro / Claro</button>
        </div>
        <div class="card">
          <h3>Acesso, Segurança & CLI</h3>
          <p style="font-size:12px;color:var(--muted)">Autenticação obrigatória ao expor fora de <code>127.0.0.1</code> (<code>FIELDOPS_ACCESS_TOKEN</code>). CLI operacional disponível em <code>scripts/fieldops_cli.py</code> e MCP em <code>scripts/fieldops_mcp.py</code>.</p>
        </div>
      </div>`;
  }
}

async function refresh(){ STATE = await api('/api/overview'); render(); }
async function execWorkflow(id){ try{ toast('Executando '+id+'...'); const osNum=document.getElementById('diagOsSelect')?.value||''; LAST_RUN_DETAIL=await api('/api/workflows/run','POST',{workflow_id:id,os_number:osNum}); await refresh(); toast('Concluído: '+LAST_RUN_DETAIL.status); }catch(e){toast(e.message);} }
async function inspectRun(id){ try{ LAST_RUN_DETAIL=await api('/api/runs/'+id); switchTab('diagnostics'); }catch(e){toast(e.message);} }
async function genReport(runId, osNum){ try{ const r=await api('/api/reports/generate','POST',{run_id:runId,os_number:osNum}); await refresh(); window.open(r.url,'_blank'); toast('Laudo gerado!'); }catch(e){toast(e.message);} }
async function genReportFromForm(){ const r=document.getElementById('repRun').value; const c=document.getElementById('repConc').value; try{ const res=await api('/api/reports/generate','POST',{run_id:r,conclusion:c}); await refresh(); window.open(res.url,'_blank'); toast('Laudo gerado!'); }catch(e){toast(e.message);} }
async function createDevice(){ try{ await api('/api/devices','POST',{device_type:devType.value,manufacturer:devMfg.value,model:devModel.value,serial_ref:devSerial.value}); await refresh(); toast('Equipamento cadastrado!'); }catch(e){toast(e.message);} }
async function createOs(){ try{ await api('/api/orders','POST',{device_id:osDev.value,client_ref:osClient.value,reported_issue:osIssue.value,client_consent:osConsent.checked}); await refresh(); toast('OS aberta!'); }catch(e){toast(e.message);} }
async function saveOsStatus(os){ try{ const st=document.getElementById('st_'+os).value; await api('/api/orders/update','POST',{os_number:os,status:st}); await refresh(); toast('OS atualizada!'); }catch(e){toast(e.message);} }
async function createSchedule(){ try{ await api('/api/schedules','POST',{workflow_id:schWf.value,recurrence:schRec.value,interval_minutes:Number(schInt.value),window_start:schStart.value,window_end:schEnd.value,start_immediately:schNow.checked}); await refresh(); toast('Agendamento criado!'); }catch(e){toast(e.message);} }
async function toggleSchedule(id,en){ try{ await api('/api/schedules/toggle','POST',{job_id:id,enabled:en}); await refresh(); }catch(e){toast(e.message);} }
async function deleteSchedule(id){ try{ await api('/api/schedules/delete','POST',{job_id:id}); await refresh(); toast('Removido'); }catch(e){toast(e.message);} }
async function runSchedulerTick(){ try{ const r=await api('/api/scheduler/tick','POST',{}); await refresh(); toast(`Tick: ${r.enqueued} enfileirada(s), ${r.processed.length} executada(s)`); }catch(e){toast(e.message);} }
async function cancelTask(id){ try{ await api('/api/queue/cancel','POST',{task_id:id}); await refresh(); toast('Tarefa cancelada'); }catch(e){toast(e.message);} }
async function runToolsAudit(){ try{ toast('Auditando adaptadores...'); await api('/api/tools/audit','POST',{}); await refresh(); toast('Auditoria concluída!'); }catch(e){toast(e.message);} }
async function runInfraCheck(){ try{ await api('/api/infra/check','POST',{}); await refresh(); toast('Infraestrutura verificada!'); }catch(e){toast(e.message);} }
async function checkConnectors(){ try{ const r=await api('/api/integrations/check','POST',{}); CONNECTORS_STATE=r.connectors; render(); toast('Conectores verificados!'); }catch(e){toast(e.message);} }
function setToolFilter(st){ TOOL_FILTER_STATE=st; render(); }
async function doLogout(){ await api('/api/auth/logout','POST',{}); location.reload(); }

async function toggleTheme(){
  const next = document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('fieldops_theme', next);
  try{ await api('/api/settings','POST',{key:'theme',value:next}); }catch(_){}
  if(ACTIVE_TAB==='settings') render();
}

const savedTheme = localStorage.getItem('fieldops_theme');
if(savedTheme) document.documentElement.setAttribute('data-theme', savedTheme);
document.getElementById('themeBtn').onclick = toggleTheme;
document.getElementById('notifBtn').onclick = () => switchTab('history');
document.getElementById('globalSearch').oninput = () => render();
document.getElementById('toggleSidebar').onclick = () => {
  const sb = document.getElementById('sidebar');
  if(window.innerWidth<=720) sb.classList.toggle('open');
  else sb.classList.toggle('collapsed');
};

buildNav();
refresh();
setInterval(refresh, 15000);
</script>
</body>
</html>
""".replace("__LOGO__", _IDT_SVG_LOGO)


def render_app_html() -> str:
    return _APP_HTML


def render_login_html() -> str:
    return _LOGIN_HTML
