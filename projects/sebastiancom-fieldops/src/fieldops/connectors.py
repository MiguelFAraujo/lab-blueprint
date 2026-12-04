"""Runtime connectors for IDT-OS (MapOS REST v1), IDT Atendimento (minimized read-only), and n8n.

Security guarantees:
- All URLs and tokens are read strictly from environment variables at runtime.
- Secret values are never logged, stored in SQLite, or returned in responses.
- Outbound message sending in IDT Atendimento is disabled by policy.
- Writes to IDT-OS default to dry_run=True unless explicitly authorized.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from fieldops.audit import record_audit


def _http_json(
    url: str,
    method: str = "GET",
    headers: dict[str, str] | None = None,
    payload: dict[str, Any] | None = None,
    timeout: float = 4.0,
) -> tuple[int, dict[str, Any], float]:
    t0 = time.monotonic()
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req_headers = {"Accept": "application/json", **(headers or {})}
    if data is not None:
        req_headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=data, method=method, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            lat = round((time.monotonic() - t0) * 1000.0, 2)
            return resp.status, (json.loads(raw) if raw.strip() else {}), lat
    except urllib.error.HTTPError as exc:
        lat = round((time.monotonic() - t0) * 1000.0, 2)
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw) if raw.strip() else {"error": str(exc)}
        except json.JSONDecodeError:
            parsed = {"error": raw[:200] or str(exc)}
        return exc.code, parsed, lat


class IdtOsClient:
    """Connector for IDT-OS REST API v1 (MapOS-compatible contract)."""

    def __init__(self, base_url: str | None = None, token: str | None = None) -> None:
        self.base_url = (base_url if base_url is not None else os.environ.get("FIELDOPS_IDTOS_URL", "")).rstrip("/")
        self._token = token if token is not None else os.environ.get("FIELDOPS_IDTOS_TOKEN", "")

    @property
    def configured(self) -> bool:
        return bool(self.base_url)

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._token}"} if self._token else {}

    def check_status(self) -> dict[str, Any]:
        if not self.configured:
            return {"service": "idt-os", "status": "NOT_CONFIGURED", "details": "Defina FIELDOPS_IDTOS_URL"}
        url = f"{self.base_url}/index.php/api/v1"
        try:
            code, body, lat = _http_json(url, headers=self._headers())
        except OSError as exc:
            return {"service": "idt-os", "status": "OFFLINE", "details": str(exc)}

        if code == 200 and body.get("status") is True:
            return {
                "service": "idt-os",
                "status": "OPERATIONAL",
                "latency_ms": lat,
                "details": "API REST v1 autenticada",
                "summary": body.get("result", {}),
            }
        if code == 401:
            return {
                "service": "idt-os",
                "status": "CONFIGURED_AUTH_REQUIRED",
                "latency_ms": lat,
                "details": "Endpoint ativo (HTTP 401 — requer FIELDOPS_IDTOS_TOKEN válido)",
            }
        return {"service": "idt-os", "status": "DEGRADED", "latency_ms": lat, "details": f"HTTP {code}"}

    def list_os(self, page: int = 0) -> dict[str, Any]:
        if not self.configured or not self._token:
            raise ValueError("IDT-OS requer FIELDOPS_IDTOS_URL e FIELDOPS_IDTOS_TOKEN configurados.")
        url = f"{self.base_url}/index.php/api/v1/os?page={page}"
        code, body, lat = _http_json(url, headers=self._headers())
        if code != 200:
            raise ValueError(f"IDT-OS retornou HTTP {code}: {body.get('message') or body.get('error', '')}")
        return {"status": "OK", "latency_ms": lat, "items": body.get("result", [])}

    def link_diagnostic_annotation(
        self,
        os_id: int | str,
        run_id: str,
        summary: str,
        dry_run: bool = True,
        actor: str = "operator",
        db_path: Path | None = None,
    ) -> dict[str, Any]:
        if not self.configured:
            raise ValueError("FIELDOPS_IDTOS_URL não configurado.")
        payload = {"anotacao": f"[FieldOps run_id={run_id}] {summary[:400]}"}
        if dry_run:
            record_audit(
                "idtos.annotate_dry_run",
                "idt_os",
                str(os_id),
                "DRY_RUN",
                actor=actor,
                details={"run_id": run_id},
                db_path=db_path,
            )
            return {"dry_run": True, "os_id": str(os_id), "payload": payload}

        if not self._token:
            raise ValueError("FIELDOPS_IDTOS_TOKEN obrigatório para escrita autorizada no IDT-OS.")
        url = f"{self.base_url}/index.php/api/v1/os/{os_id}/anotacoes"
        code, body, lat = _http_json(url, method="POST", headers=self._headers(), payload=payload)
        if code not in (200, 201):
            record_audit("idtos.annotate", "idt_os", str(os_id), "FAILED", actor=actor, details={"http": code}, db_path=db_path)
            raise ValueError(f"Falha ao anexar anotação na OS {os_id}: HTTP {code}")
        record_audit("idtos.annotate", "idt_os", str(os_id), "OK", actor=actor, details={"run_id": run_id}, db_path=db_path)
        return {"dry_run": False, "os_id": str(os_id), "latency_ms": lat, "response": body}


class IdtAtendimentoClient:
    """Minimized read-only connector for IDT Atendimento (no chat transcripts, outbound send disabled)."""

    OUTBOUND_MESSAGING_ENABLED = False

    def __init__(self, base_url: str | None = None, token: str | None = None) -> None:
        self.base_url = (base_url if base_url is not None else os.environ.get("FIELDOPS_ATENDIMENTO_URL", "")).rstrip("/")
        self._token = token if token is not None else os.environ.get("FIELDOPS_ATENDIMENTO_TOKEN", "")

    @property
    def configured(self) -> bool:
        return bool(self.base_url)

    def fetch_aggregated_status(self) -> dict[str, Any]:
        if not self.configured:
            return {
                "service": "idt-atendimento",
                "status": "NOT_CONFIGURED",
                "outbound_messaging": False,
                "details": "Defina FIELDOPS_ATENDIMENTO_URL",
            }
        headers = {"Authorization": f"Bearer {self._token}"} if self._token else {}
        url = f"{self.base_url}/api/status"
        try:
            code, body, lat = _http_json(url, headers=headers)
        except OSError as exc:
            return {"service": "idt-atendimento", "status": "OFFLINE", "outbound_messaging": False, "details": str(exc)}

        if code != 200:
            return {"service": "idt-atendimento", "status": "DEGRADED", "latency_ms": lat, "outbound_messaging": False, "details": f"HTTP {code}"}

        # Minimize strictly to aggregate counters/references — never store message bodies
        metrics = {
            "active_sessions": int(body.get("active_sessions", 0)),
            "pending_conversations": int(body.get("pending_conversations", 0)),
            "human_handoffs": int(body.get("human_handoffs", 0)),
            "scheduled_appointments": int(body.get("scheduled_appointments", 0)),
            "waha_connected": bool(body.get("waha_connected", False)),
        }
        return {
            "service": "idt-atendimento",
            "status": "OPERATIONAL",
            "latency_ms": lat,
            "outbound_messaging": False,
            "metrics": metrics,
            "details": "Conectado em modo somente leitura minimizado",
        }


class N8nClient:
    """Read-only health check and dry-run-first trigger for n8n."""

    def __init__(self, base_url: str | None = None, webhook_url: str | None = None) -> None:
        self.base_url = (base_url if base_url is not None else os.environ.get("FIELDOPS_N8N_URL", "")).rstrip("/")
        self.webhook_url = webhook_url if webhook_url is not None else os.environ.get("FIELDOPS_N8N_WEBHOOK_URL", "")

    def check_health(self) -> dict[str, Any]:
        if not self.base_url:
            return {"service": "n8n", "status": "NOT_CONFIGURED", "details": "Defina FIELDOPS_N8N_URL"}
        try:
            code, body, lat = _http_json(f"{self.base_url}/healthz")
            st = "OPERATIONAL" if code == 200 else "DEGRADED"
            return {"service": "n8n", "status": st, "latency_ms": lat, "details": f"HTTP {code}", "body": body}
        except OSError as exc:
            return {"service": "n8n", "status": "OFFLINE", "details": str(exc)}

    def trigger_webhook(
        self,
        event_type: str,
        correlation_ids: dict[str, str],
        dry_run: bool = True,
        actor: str = "operator",
        db_path: Path | None = None,
    ) -> dict[str, Any]:
        payload = {"event_type": event_type, "correlation": correlation_ids}
        if dry_run or not self.webhook_url:
            record_audit("n8n.webhook_dry_run", "n8n", event_type, "DRY_RUN", actor=actor, details=correlation_ids, db_path=db_path)
            return {"dry_run": True, "webhook_configured": bool(self.webhook_url), "payload": payload}
        code, body, lat = _http_json(self.webhook_url, method="POST", payload=payload)
        res_state = "OK" if 200 <= code < 300 else "FAILED"
        record_audit("n8n.webhook", "n8n", event_type, res_state, actor=actor, details={"http": code, **correlation_ids}, db_path=db_path)
        return {"dry_run": False, "http_status": code, "latency_ms": lat, "response": body}


def check_all_connectors() -> list[dict[str, Any]]:
    return [
        IdtOsClient().check_status(),
        IdtAtendimentoClient().fetch_aggregated_status(),
        N8nClient().check_health(),
    ]
