"""Contract and integration tests for IDT-OS, IDT Atendimento, and n8n connectors."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from fieldops.audit import list_audit_events
from fieldops.connectors import IdtAtendimentoClient, IdtOsClient, N8nClient


def _start_mock_server(handler_cls):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def test_idtos_contract_auth_read_and_dry_run(tmp_path: Path):
    posted = []

    class MockIdtOs(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Authorization") != "Bearer test-token":
                self.send_response(401)
                self.end_headers()
                self.wfile.write(b'{"status":false,"message":"Unauthorized"}')
                return
            if self.path.startswith("/index.php/api/v1/os"):
                body = json.dumps({"status": True, "result": [{"idOs": 101, "status": "Aberto"}]}).encode()
            else:
                body = json.dumps({"status": True, "result": {"countOs": 10, "clientes": 5}}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode()
            posted.append((self.path, json.loads(raw)))
            self.send_response(201)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":true,"message":"Anotacao registrada"}')

        def log_message(self, *_args):
            pass

    srv, base = _start_mock_server(MockIdtOs)
    db = tmp_path / "idtos.sqlite3"
    try:
        unauth = IdtOsClient(base_url=base, token="")
        st_unauth = unauth.check_status()
        assert st_unauth["status"] == "CONFIGURED_AUTH_REQUIRED"

        client = IdtOsClient(base_url=base, token="test-token")
        st_ok = client.check_status()
        assert st_ok["status"] == "OPERATIONAL"
        assert st_ok["summary"]["countOs"] == 10

        orders = client.list_os()
        assert orders["items"][0]["idOs"] == 101

        # dry_run=True must NOT POST to IDT-OS
        dry = client.link_diagnostic_annotation(101, "run-abc", "SMART OK", dry_run=True, db_path=db)
        assert dry["dry_run"] is True
        assert posted == []

        # dry_run=False posts to /os/101/anotacoes and logs audit
        real = client.link_diagnostic_annotation(101, "run-abc", "SMART OK", dry_run=False, db_path=db)
        assert real["dry_run"] is False
        assert len(posted) == 1
        assert posted[0][0] == "/index.php/api/v1/os/101/anotacoes"
        assert "run_id=run-abc" in posted[0][1]["anotacao"]
        assert any(e["event_type"] == "idtos.annotate" for e in list_audit_events(db_path=db))
    finally:
        srv.shutdown()
        srv.server_close()


def test_idt_atendimento_minimized_and_n8n_offline_resilience(tmp_path: Path):
    class MockAtendimento(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps({
                "active_sessions": 2,
                "pending_conversations": 3,
                "human_handoffs": 1,
                "scheduled_appointments": 4,
                "waha_connected": True,
                "raw_messages_should_be_ignored": ["secret chat content"],
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    srv, base = _start_mock_server(MockAtendimento)
    try:
        client = IdtAtendimentoClient(base_url=base)
        assert client.OUTBOUND_MESSAGING_ENABLED is False
        res = client.fetch_aggregated_status()
        assert res["status"] == "OPERATIONAL"
        assert res["outbound_messaging"] is False
        assert res["metrics"]["pending_conversations"] == 3
        assert "raw_messages_should_be_ignored" not in json.dumps(res)
    finally:
        srv.shutdown()
        srv.server_close()

    # Offline resilience for n8n
    n8n = N8nClient(base_url="http://127.0.0.1:9")
    health = n8n.check_health()
    assert health["status"] == "OFFLINE"
