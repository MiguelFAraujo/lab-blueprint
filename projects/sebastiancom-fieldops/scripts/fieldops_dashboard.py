#!/usr/bin/env python3
"""Read-only/local-first FieldOps 2.0 web dashboard & REST API; binds to loopback only."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fieldops.web import create_server  # noqa: E402


def main() -> None:
    server = create_server("127.0.0.1", 8787)
    print("SebastianCom FieldOps 2.0 dashboard: http://127.0.0.1:8787")
    print("Bound to loopback only. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping FieldOps 2.0 dashboard.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
