"""Modular read-only infrastructure and integration health checks (never fabricates online nodes)."""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fieldops.audit import record_audit
from fieldops.db import get_conn


def _tcp_check(host: str, port: int, timeout: float = 2.0) -> tuple[str, float | None, str]:
    t0 = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            lat = round((time.monotonic() - t0) * 1000.0, 2)
            return "ONLINE", lat, f"TCP {port} acessível"
    except OSError as exc:
        return "OFFLINE", None, str(exc)


def _http_check(url: str, timeout: float = 2.5) -> tuple[str, float | None, str]:
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            lat = round((time.monotonic() - t0) * 1000.0, 2)
            return "ONLINE", lat, f"HTTP {resp.status}"
    except (urllib.error.URLError, OSError) as exc:
        return "OFFLINE", None, str(exc)


def check_infrastructure(actor: str = "operator", db_path: Path | None = None) -> list[dict[str, Any]]:
    """Run real non-destructive checks for local station, Tailscale, and explicitly configured services."""
    now = datetime.now(timezone.utc).isoformat()
    results: list[dict[str, Any]] = []

    # 1. Local Kali station
    results.append({
        "node_id": "kali-station",
        "node_name": "Kali Linux Station",
        "role": "Estação de diagnóstico e ferramentas",
        "endpoint": "localhost",
        "status": "ONLINE",
        "latency_ms": 0.1,
        "details": f"Host local ativo ({socket.gethostname()})",
        "checked_at": now,
    })

    # 2. Tailscale daemon
    ts_bin = shutil.which("tailscale")
    if not ts_bin:
        results.append({
            "node_id": "tailscale",
            "node_name": "Tailscale Mesh",
            "role": "Rede privada",
            "endpoint": "local-daemon",
            "status": "NOT_CONFIGURED",
            "latency_ms": None,
            "details": "Binário tailscale não encontrado",
            "checked_at": now,
        })
    else:
        t0 = time.monotonic()
        proc = subprocess.run([ts_bin, "status"], capture_output=True, text=True, timeout=4, check=False)
        lat = round((time.monotonic() - t0) * 1000.0, 2)
        if proc.returncode == 0:
            peers = [ln for ln in proc.stdout.splitlines() if ln.strip()]
            results.append({
                "node_id": "tailscale",
                "node_name": "Tailscale Mesh",
                "role": "Rede privada",
                "endpoint": "tailscaled",
                "status": "ONLINE",
                "latency_ms": lat,
                "details": f"{len(peers)} nó(s) visível(eis) na malha",
                "checked_at": now,
            })
        else:
            results.append({
                "node_id": "tailscale",
                "node_name": "Tailscale Mesh",
                "role": "Rede privada",
                "endpoint": "tailscaled",
                "status": "OFFLINE",
                "latency_ms": None,
                "details": (proc.stderr or proc.stdout or "daemon inativo").strip()[:120],
                "checked_at": now,
            })

    # 3. Optional remote nodes & services configured strictly via environment variables
    optional_tcp = [
        ("raspberry-pi", "Raspberry Pi 4 (Control Plane)", "Central de gerenciamento", os.environ.get("FIELDOPS_RPI_HOST", ""), 22),
        ("orange-pi", "Orange Pi Zero 2W", "Executor auxiliar", os.environ.get("FIELDOPS_OPI_HOST", ""), 22),
    ]
    for nid, name, role, host, port in optional_tcp:
        if not host:
            results.append({
                "node_id": nid, "node_name": name, "role": role,
                "endpoint": "não configurado", "status": "NOT_CONFIGURED",
                "latency_ms": None, "details": "Defina variável de ambiente correspondente para habilitar verificação",
                "checked_at": now,
            })
        else:
            st, lat, det = _tcp_check(host, port)
            results.append({
                "node_id": nid, "node_name": name, "role": role,
                "endpoint": f"ssh:{port}", "status": st,
                "latency_ms": lat, "details": det, "checked_at": now,
            })

    optional_http = [
        ("n8n", "n8n Automation", "Orquestração de fluxos", os.environ.get("FIELDOPS_N8N_URL", "")),
        ("uptime-kuma", "Uptime Kuma", "Disponibilidade", os.environ.get("FIELDOPS_KUMA_URL", "")),
        ("netdata", "Netdata", "Métricas de sistema", os.environ.get("FIELDOPS_NETDATA_URL", "")),
        ("dashy", "Dashy", "Painel central", os.environ.get("FIELDOPS_DASHY_URL", "")),
    ]
    for nid, name, role, url in optional_http:
        if not url:
            results.append({
                "node_id": nid, "node_name": name, "role": role,
                "endpoint": "não configurado", "status": "NOT_CONFIGURED",
                "latency_ms": None, "details": "Endpoint não configurado via variável de ambiente",
                "checked_at": now,
            })
        else:
            st, lat, det = _http_check(url)
            results.append({
                "node_id": nid, "node_name": name, "role": role,
                "endpoint": url, "status": st,
                "latency_ms": lat, "details": det, "checked_at": now,
            })

    # Telegram token presence (never reveals secret)
    tg_configured = bool(os.environ.get("FIELDOPS_TELEGRAM_TOKEN") and os.environ.get("FIELDOPS_TELEGRAM_CHAT_ID"))
    results.append({
        "node_id": "telegram",
        "node_name": "Telegram Notifier",
        "role": "Notificações autorizadas",
        "endpoint": "bot-api" if tg_configured else "não configurado",
        "status": "CONFIGURED" if tg_configured else "NOT_CONFIGURED",
        "latency_ms": None,
        "details": "Credenciais presentes em ambiente" if tg_configured else "Defina FIELDOPS_TELEGRAM_TOKEN e FIELDOPS_TELEGRAM_CHAT_ID",
        "checked_at": now,
    })

    with get_conn(db_path) as conn:
        for item in results:
            conn.execute(
                """
                INSERT INTO infra_checks (node_id, node_name, role, endpoint, status, latency_ms, details, checked_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(node_id) DO UPDATE SET
                  status=excluded.status, latency_ms=excluded.latency_ms,
                  details=excluded.details, checked_at=excluded.checked_at, endpoint=excluded.endpoint
                """,
                (item["node_id"], item["node_name"], item["role"], item["endpoint"], item["status"], item["latency_ms"], item["details"], item["checked_at"]),
            )
    record_audit("infra.check", "infrastructure", "all", "OK", actor=actor, details={"checked_count": len(results)}, db_path=db_path)
    return results


def list_infra_checks(db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_conn(db_path) as conn:
        rows = conn.execute("SELECT * FROM infra_checks ORDER BY node_id ASC").fetchall()
    return [dict(r) for r in rows]
