from fieldops_core import ALLOWED_READONLY, WORKFLOWS, coverage, run_workflow


def test_catalog_coverage_gate_is_evidence_based(monkeypatch):
    catalog = [
        {"id": "a", "binary": "a", "category": "test", "mode": "read_only"},
        {"id": "b", "binary": "b", "category": "test", "mode": "read_only"},
        {"id": "c", "binary": "c", "category": "test", "mode": "read_only"},
    ]
    status = {
        "adapters": {
            "a": {"status": "validated", "smoke_test_passed": True,
                  "workflow_id": "hardware_quick", "evidence_ref": "run-1"},
            "b": {"status": "implemented", "smoke_test_passed": False,
                  "workflow_id": "hardware_quick"},
        }
    }
    monkeypatch.setattr("fieldops_core.load_catalog", lambda: catalog)
    monkeypatch.setattr("fieldops_core.load_adapter_status", lambda: status)
    monkeypatch.setattr("fieldops_core.shutil.which", lambda name: f"/usr/bin/{name}")
    result = coverage()
    assert result["eligible_installed"] == 3
    assert result["validated_adapters"] == 1
    assert result["required_validated_adapters"] == 2
    assert result["gate"] == "PENDING"


def test_workflows_only_use_allowlisted_binaries():
    assert {
        "hardware_quick",
        "hardware_extended",
        "network_baseline",
        "storage_inventory",
        "wireless_inventory",
        "forensics_triage",
        "firmware_inspect",
        "traffic_pcap_inspect",
        "security_and_reporting",
    }.issubset(set(WORKFLOWS))
    for wf in WORKFLOWS.values():
        assert wf["mode"] == "read_only"
        for argv in wf["commands"]:
            assert argv[0] in ALLOWED_READONLY


def test_unknown_workflow_is_rejected():
    try:
        run_workflow("arbitrary-command")
    except ValueError as exc:
        assert "not found" in str(exc)
    else:
        raise AssertionError("Unknown workflow must be rejected")
