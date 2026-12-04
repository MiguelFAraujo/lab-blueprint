from adapters import build_adapters
from fieldops_core import ALLOWED_READONLY, WORKFLOWS, coverage, run_workflow


def test_callable_version_only_does_not_count_as_functional(monkeypatch):
    catalog = [
        {"id": "a", "binary": "a", "category": "test", "mode": "read_only"},
        {"id": "b", "binary": "b", "category": "test", "mode": "read_only"},
        {"id": "c", "binary": "c", "category": "test", "mode": "read_only"},
    ]
    status = {
        "adapters": {
            "a": {
                "status": "validated",
                "quality_state": "VALIDATED",
                "version_check_only": False,
                "smoke_test_passed": True,
                "workflow_id": "hardware_quick",
                "evidence_ref": "reports/run-1.json",
            },
            "b": {
                "status": "callable",
                "quality_state": "CALLABLE",
                "version_check_only": True,
                "smoke_test_passed": True,
                "workflow_id": "hardware_quick",
                "evidence_ref": "reports/run-1.json",
            },
        }
    }
    monkeypatch.setattr("fieldops_core.load_catalog", lambda: catalog)
    monkeypatch.setattr("fieldops_core.load_adapter_status", lambda: status)
    monkeypatch.setattr("fieldops_core.shutil.which", lambda name: f"/usr/bin/{name}")

    result = coverage()
    assert result["eligible_installed"] == 3
    assert result["callable_adapters"] == 2
    assert result["validated_adapters"] == 1
    assert result["required_validated_adapters"] == 2
    assert result["gate"] == "PENDING"


def test_standardized_adapters_and_workflows_respect_allowlist():
    adapters = build_adapters()
    functional = [a for a in adapters if not a.version_check_only]
    assert len(functional) >= 44
    for ad in adapters:
        assert ad.argv[0] in ALLOWED_READONLY
        assert ad.workflow_id in WORKFLOWS
        if not ad.version_check_only:
            assert "--version" not in ad.argv
            assert "-V" not in ad.argv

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
