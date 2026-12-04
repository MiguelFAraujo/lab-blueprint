#!/usr/bin/env python3
"""IDT FieldOps web dashboard & REST API entrypoint (loopback by default; token-enforced if remote)."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from fieldops.web import create_server  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="IDT FieldOps Web Server")
    parser.add_argument("--host", default=os.environ.get("FIELDOPS_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("FIELDOPS_PORT", "8787")))
    parser.add_argument("--token", default=os.environ.get("FIELDOPS_ACCESS_TOKEN", ""))
    args = parser.parse_args()

    server = create_server(args.host, args.port, access_token=args.token)
    print(f"IDT FieldOps dashboard: http://{args.host}:{args.port}")
    if server.access_token:
        print("Access control: ENABLED (token/session required).")
        if not args.token and args.host not in ("127.0.0.1", "localhost", "::1"):
            print("Ephemeral remote token generated for non-loopback bind (pass FIELDOPS_ACCESS_TOKEN to set a fixed one).")
    else:
        print("Bound to loopback only (127.0.0.1).")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping IDT FieldOps dashboard.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
