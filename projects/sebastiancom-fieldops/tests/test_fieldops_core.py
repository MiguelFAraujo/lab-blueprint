from fieldops_core import coverage, run_workflow, WORKFLOWS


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


def test_workflow_catalog_is_fixed():
    assert set(WORKFLOWS) == {
        "hardware_quick", "network_baseline", "storage_inventory"
    }


def test_unknown_workflow_is_rejected():
    try:
        run_workflow("arbitrary-command")
    except ValueError as exc:
        assert "not found" in str(exc)
    else:
        raise AssertionError("Unknown workflow must be rejected")
