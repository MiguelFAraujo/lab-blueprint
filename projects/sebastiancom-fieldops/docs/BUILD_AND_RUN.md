# Build, installation and run

## Requirements

- Kali Linux or Debian-derived Linux, Python 3.11+.
- User account with ordinary permissions. Do not launch FieldOps as root.
- Optional: Antigravity IDE/CLI for MCP integration.

## Local installation

From this directory:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install "mcp[cli]" pytest
```

Run the actual Kali inventory:

```bash
python scripts/fieldops_core.py
```

Start the read-only local dashboard:

```bash
python scripts/fieldops_dashboard.py
```

Open `http://127.0.0.1:8787`. The server binds only to loopback and exposes no run/command endpoint.

## MCP for Antigravity

The current Antigravity documentation supports a local stdio MCP server configured using `command` and `args`, with workspace configuration at `.agents/mcp_config.json` (or global `~/.gemini/config/mcp_config.json`). Official documentation: https://antigravity.google/docs/ide-mcp

1. Copy `.agents/mcp_config.example.json` to `.agents/mcp_config.json`.
2. Replace `/ABSOLUTE/PATH/TO/PROJECT` with the absolute path to this folder.
3. Confirm the Python executable and install `mcp[cli]` into that environment.
4. Restart/reload MCP servers in Antigravity's MCP panel.

Example local MCP entry:

```json
{
  "mcpServers": {
    "sebastiancom-fieldops": {
      "command": "/ABSOLUTE/PATH/TO/PROJECT/.venv/bin/python",
      "args": ["/ABSOLUTE/PATH/TO/PROJECT/scripts/fieldops_mcp.py"]
    }
  }
}
```

## Available MCP tools

- `inventory_tools`: discover the local catalog binaries.
- `get_tool_coverage`: show actual numerator, denominator and 40% gate.
- `list_workflows`: list fixed profiles.
- `run_readonly_workflow`: run only a predefined read-only profile.
- `recent_execution_history`: list recent run metadata.

The server intentionally does not expose arbitrary shell execution.

## First milestone workflow tests

```bash
python -m compileall -q scripts
python -m pytest -q
```

The coverage gate remains PENDING until each adapter has a successful smoke test and evidence reference in local `config/adapter-status.json`. Do not edit status entries manually to claim success: have the adapter runner write evidence after a real, successful test.

## Data

Runtime files are written under `data/` and `reports/`; both are ignored by Git. Never commit real client reports, PCAPs, disk images, serial numbers, internal addresses or credentials.

## Scope and safety

The initial profiles are read-only and local. Active scans, wireless injection, exploitation, credential testing, data recovery writes, stress tests, firmware flashing and infrastructure changes are not provided as automatic workflows. Any future profile must be designed with explicit scope authorization and approval.
