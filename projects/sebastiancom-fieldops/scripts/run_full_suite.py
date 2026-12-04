#!/usr/bin/env python3
"""Single-command test suite runner with structured timestamped JSON report."""
from __future__ import annotations

import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "reports" / "test-suite-report.json"


def main() -> int:
    started_at = datetime.now(timezone.utc).isoformat()
    t0 = time.monotonic()

    compile_proc = subprocess.run(
        [sys.executable, "-m", "compileall", "-q", "src", "scripts", "tests"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    pytest_proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-v"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    duration = round(time.monotonic() - t0, 3)

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "suite": "sebastiancom-fieldops-2.0",
        "started_at": started_at,
        "duration_seconds": duration,
        "compileall_rc": compile_proc.returncode,
        "pytest_rc": pytest_proc.returncode,
        "passed": compile_proc.returncode == 0 and pytest_proc.returncode == 0,
        "pytest_stdout": pytest_proc.stdout,
        "pytest_stderr": pytest_proc.stderr,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(pytest_proc.stdout)
    if pytest_proc.stderr:
        print(pytest_proc.stderr, file=sys.stderr)
    print(f"[run_full_suite] Report: {REPORT_PATH} | Duration: {duration}s | Passed: {report['passed']}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
