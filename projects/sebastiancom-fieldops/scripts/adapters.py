#!/usr/bin/env python3
"""Standardized tool adapters with real execution, structured parsers, and quality states."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"

# Allowed quality states per Missão 004
STATES = {"DETECTED", "CALLABLE", "FUNCTIONAL", "VALIDATED", "BLOCKED", "NOT_TESTED"}


@dataclass(frozen=True)
class ToolAdapter:
    tool_id: str
    binary: str
    category: str
    workflow_id: str
    purpose: str
    argv: tuple[str, ...]
    parser: Callable[[str, str, int], dict[str, Any]]
    version_check_only: bool = False


def _parse_nonempty(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    if rc != 0 or not lines:
        raise ValueError("Empty or failed output")
    return {"line_count": len(lines), "preview": lines[0][:120]}


def _parse_json_obj(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("Command failed")
    data = json.loads(stdout)
    if isinstance(data, dict):
        return {"keys": list(data.keys())[:10]}
    if isinstance(data, list):
        return {"items": len(data)}
    raise ValueError("Unexpected JSON type")


def _parse_lscpu(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("lscpu failed")
    data = json.loads(stdout)
    fields = {item["field"].rstrip(":"): item["data"] for item in data.get("lscpu", [])}
    if "Architecture" not in fields:
        raise ValueError("Missing Architecture in lscpu output")
    return {"architecture": fields["Architecture"], "model_name": fields.get("Model name", "")}


def _parse_free(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("free failed")
    for line in stdout.splitlines():
        if line.startswith("Mem:"):
            parts = line.split()
            return {"total_mb": int(parts[1]), "used_mb": int(parts[2]), "available_mb": int(parts[-1])}
    raise ValueError("Mem row not found")


def _parse_lsblk(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("lsblk failed")
    data = json.loads(stdout)
    devs = data.get("blockdevices", [])
    if not devs:
        raise ValueError("No block devices parsed")
    return {"device_count": len(devs), "devices": [d.get("name") for d in devs]}


def _parse_df(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    lines = [ln for ln in stdout.splitlines() if ln.strip()]
    if rc != 0 or len(lines) < 2:
        raise ValueError("df output invalid")
    return {"filesystem_count": len(lines) - 1}


def _parse_smartctl_scan(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("smartctl --scan failed")
    devs = [ln.split()[0] for ln in stdout.splitlines() if ln.strip().startswith("/dev/")]
    return {"scanned_devices": devs}


def _parse_ethtool(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "driver:" not in stdout:
        raise ValueError("ethtool driver info missing")
    info = {}
    for line in stdout.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            info[k.strip()] = v.strip()
    return {"driver": info.get("driver", ""), "version": info.get("version", "")}


def _parse_ip_json(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("ip -j failed")
    ifaces = json.loads(stdout)
    if not ifaces:
        raise ValueError("No interfaces found")
    return {"interfaces": [i.get("ifname") for i in ifaces]}


def _parse_rfkill(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("rfkill -J failed")
    data = json.loads(stdout)
    devs = data.get("rfkilldevices", [])
    return {"rfkill_count": len(devs), "types": [d.get("type") for d in devs]}


def _parse_iw(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("iw dev failed")
    ifaces = re.findall(r"Interface\s+(\S+)", stdout)
    return {"wireless_interfaces": ifaces}


def _parse_btmgmt(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "Index list" not in stdout:
        raise ValueError("btmgmt info invalid")
    return {"summary": stdout.strip().splitlines()[0]}


def _parse_sha256(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("sha256sum failed")
    digest = stdout.strip().split()[0]
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid SHA-256 digest")
    return {"sha256": digest}


def _parse_strings(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "SebastianCom FieldOps" not in stdout:
        raise ValueError("Expected string marker missing")
    return {"strings_count": len(stdout.splitlines())}


def _parse_file_type(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "text" not in stdout.lower():
        raise ValueError("Unexpected file type")
    return {"mime_description": stdout.strip()}


def _parse_exiftool(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0:
        raise ValueError("exiftool failed")
    rows = json.loads(stdout)
    if not rows or "FileType" not in rows[0]:
        raise ValueError("Missing FileType in exiftool JSON")
    return {"file_type": rows[0]["FileType"], "page_count": rows[0].get("PageCount")}


def _parse_7z(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "sample.txt" not in stdout:
        raise ValueError("Archive entry sample.txt not found")
    return {"archive_verified": True}


def _parse_pdfid(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "/Page" not in stdout:
        raise ValueError("PDF tags not parsed")
    return {"pdf_header_detected": True}


def _parse_pdf_parser(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "Catalog" not in stdout:
        raise ValueError("PDF stats invalid")
    return {"stats_parsed": True}


def _parse_readelf(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "ELF Header:" not in stdout:
        raise ValueError("ELF header not found")
    m = re.search(r"Machine:\s+(.+)", stdout)
    return {"machine": m.group(1).strip() if m else "unknown"}


def _parse_objdump(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "file format" not in stdout:
        raise ValueError("objdump header not found")
    return {"header_parsed": True}


def _parse_r2(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "bintype" not in stdout:
        raise ValueError("r2 binary info missing")
    return {"bintype_parsed": True}


def _parse_gdb(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "Entry point:" not in stdout:
        raise ValueError("gdb target info missing")
    return {"entry_point_parsed": True}


def _parse_capinfos(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "Number of packets" not in stdout:
        raise ValueError("capinfos packet count missing")
    return {"packets_parsed": True}


def _parse_captype(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "pcap" not in stdout.lower():
        raise ValueError("captype format missing")
    return {"capture_type": stdout.strip()}


def _parse_tshark(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    if rc != 0 or not lines or "127.0.0.1" not in lines[0]:
        raise ValueError("tshark packet fields not parsed")
    return {"packet_rows": len(lines), "first_row": lines[0]}


def _parse_file_created(path: Path) -> Callable[[str, str, int], dict[str, Any]]:
    def _inner(stdout: str, stderr: str, rc: int) -> dict[str, Any]:
        if rc != 0 or not path.exists() or path.stat().st_size == 0:
            raise ValueError(f"Expected output file missing: {path}")
        return {"output_bytes": path.stat().st_size, "note": (stdout or stderr).strip()[:80]}
    return _inner


def _parse_yara(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "FieldOpsSampleRule" not in stdout:
        raise ValueError("YARA rule match missing")
    return {"matched_rule": "FieldOpsSampleRule"}


def _parse_jq(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or stdout.strip() != "SebastianCom FieldOps":
        raise ValueError("Unexpected jq result")
    return {"project": stdout.strip()}


def _parse_sqlite(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or stdout.strip() != "42":
        raise ValueError("Unexpected sqlite3 query output")
    return {"query_result": 42}


def _parse_pytest(stdout: str, _stderr: str, rc: int) -> dict[str, Any]:
    if rc != 0 or "test_" not in stdout:
        raise ValueError("No tests collected")
    tests = [ln for ln in stdout.splitlines() if "::test_" in ln]
    return {"collected_tests": len(tests)}


def _parse_version_only(stdout: str, stderr: str, rc: int) -> dict[str, Any]:
    text = (stdout or stderr).strip()
    if rc != 0 or not text:
        raise ValueError("Executable failed version check")
    return {"version_line": text.splitlines()[0][:100]}


def build_adapters() -> list[ToolAdapter]:
    """Return all registered adapters (functional real-task adapters + version-only callable ones)."""
    return [
        # Hardware & System (11 functional)
        ToolAdapter("uname", "uname", "system", "hardware_quick", "Kernel and OS identification", ("uname", "-a"), _parse_nonempty),
        ToolAdapter("lscpu", "lscpu", "hardware", "hardware_quick", "CPU architecture and core parser", ("lscpu", "-J"), _parse_lscpu),
        ToolAdapter("free", "free", "hardware", "hardware_quick", "Memory capacity and usage parser", ("free", "-m"), _parse_free),
        ToolAdapter("lsblk", "lsblk", "hardware", "storage_inventory", "Block devices JSON parser", ("lsblk", "-J", "-b", "-o", "NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT,MODEL"), _parse_lsblk),
        ToolAdapter("df", "df", "storage", "storage_inventory", "Filesystem capacity parser", ("df", "-PT"), _parse_df),
        ToolAdapter("findmnt", "findmnt", "hardware", "storage_inventory", "Mountpoints JSON parser", ("findmnt", "-J"), _parse_json_obj),
        ToolAdapter("lspci", "lspci", "hardware", "hardware_extended", "PCI devices inventory", ("lspci",), _parse_nonempty),
        ToolAdapter("lsusb", "lsusb", "hardware", "hardware_extended", "USB buses and devices inventory", ("lsusb",), _parse_nonempty),
        ToolAdapter("sensors", "sensors", "hardware", "hardware_extended", "Hardware temperature sensors JSON", ("sensors", "-j"), _parse_json_obj),
        ToolAdapter("udisksctl", "udisksctl", "hardware", "hardware_extended", "Block drives status", ("udisksctl", "status"), _parse_nonempty),
        ToolAdapter("smartctl", "smartctl", "hardware", "hardware_extended", "SMART capable device scanner", ("smartctl", "--scan"), _parse_smartctl_scan),

        # Network & Wireless (8 functional)
        ToolAdapter("ip", "ip", "network", "network_baseline", "Network interfaces JSON parser", ("ip", "-j", "addr", "show"), _parse_ip_json),
        ToolAdapter("dig", "dig", "network", "network_baseline", "Local DNS resolution check", ("dig", "+short", "localhost"), _parse_nonempty),
        ToolAdapter("host", "host", "network", "network_baseline", "Local host lookup", ("host", "localhost"), _parse_nonempty),
        ToolAdapter("traceroute", "traceroute", "network", "network_baseline", "Local loopback hop trace", ("traceroute", "-n", "-m", "2", "127.0.0.1"), _parse_nonempty),
        ToolAdapter("ethtool", "ethtool", "hardware", "network_baseline", "NIC driver and version inspection", ("ethtool", "-i", "eth0"), _parse_ethtool),
        ToolAdapter("iw", "iw", "wireless", "wireless_inventory", "Wireless interface inventory", ("iw", "dev"), _parse_iw),
        ToolAdapter("rfkill", "rfkill", "wireless", "wireless_inventory", "Wireless kill-switch JSON state", ("rfkill", "-J"), _parse_rfkill),
        ToolAdapter("btmgmt", "btmgmt", "wireless", "wireless_inventory", "Bluetooth controller index info", ("btmgmt", "info"), _parse_btmgmt),

        # Forensics & File Analysis (12 functional)
        ToolAdapter("file", "file", "forensics", "forensics_triage", "File magic type identification", ("file", "-b", str(FIXTURES / "sample.txt")), _parse_file_type),
        ToolAdapter("strings", "strings", "forensics", "forensics_triage", "ASCII strings extraction", ("strings", str(FIXTURES / "sample.txt")), _parse_strings),
        ToolAdapter("xxd", "xxd", "forensics", "forensics_triage", "Hexadecimal dump inspection", ("xxd", "-l", "32", str(FIXTURES / "sample.txt")), _parse_nonempty),
        ToolAdapter("sha256sum", "sha256sum", "reporting", "forensics_triage", "SHA-256 cryptographic hash", ("sha256sum", str(FIXTURES / "sample.txt")), _parse_sha256),
        ToolAdapter("hashdeep", "hashdeep", "forensics", "forensics_triage", "Recursive MD5/SHA256 audit", ("hashdeep", str(FIXTURES / "sample.txt")), _parse_nonempty),
        ToolAdapter("ssdeep", "ssdeep", "forensics", "forensics_triage", "Context-triggered piecewise hash", ("ssdeep", "-s", str(FIXTURES / "sample.txt")), _parse_nonempty),
        ToolAdapter("exiftool", "exiftool", "forensics", "forensics_triage", "PDF metadata JSON extraction", ("exiftool", "-j", str(FIXTURES / "sample.pdf")), _parse_exiftool),
        ToolAdapter("7z", "7z", "forensics", "forensics_triage", "Archive content listing", ("7z", "l", str(FIXTURES / "sample.zip")), _parse_7z),
        ToolAdapter("pdfid", "pdfid", "forensics", "forensics_triage", "PDF structural tag scanner", ("pdfid", str(FIXTURES / "sample.pdf")), _parse_pdfid),
        ToolAdapter("pdf-parser", "pdf-parser", "forensics", "forensics_triage", "PDF object statistics parser", ("pdf-parser", "--stats", str(FIXTURES / "sample.pdf")), _parse_pdf_parser),
        ToolAdapter("binwalk", "binwalk", "forensics", "forensics_triage", "Embedded signature scanner", ("binwalk", str(FIXTURES / "sample.zip")), _parse_nonempty),
        ToolAdapter("binwalk3", "binwalk3", "forensics", "forensics_triage", "Binwalk v3 signature scanner", ("binwalk3", str(FIXTURES / "sample.zip")), _parse_nonempty),

        # Firmware & Binary Inspection (4 functional)
        ToolAdapter("readelf", "readelf", "firmware", "firmware_inspect", "ELF header inspection", ("readelf", "-h", "/bin/ls"), _parse_readelf),
        ToolAdapter("objdump", "objdump", "firmware", "firmware_inspect", "Binary format header inspection", ("objdump", "-f", "/bin/ls"), _parse_objdump),
        ToolAdapter("r2", "r2", "firmware", "firmware_inspect", "Radare2 binary metadata extraction", ("r2", "-q", "-c", "iI", "/bin/ls"), _parse_r2),
        ToolAdapter("gdb", "gdb", "firmware", "firmware_inspect", "GDB batch target symbol inspection", ("gdb", "-batch", "-ex", "file /bin/ls", "-ex", "info target"), _parse_gdb),

        # Traffic & PCAP (7 functional)
        ToolAdapter("capinfos", "capinfos", "traffic", "traffic_pcap_inspect", "PCAP metadata and packet count", ("capinfos", "-M", str(FIXTURES / "sample.pcap")), _parse_capinfos),
        ToolAdapter("captype", "captype", "traffic", "traffic_pcap_inspect", "PCAP file format detector", ("captype", str(FIXTURES / "sample.pcap")), _parse_captype),
        ToolAdapter("tshark", "tshark", "traffic", "traffic_pcap_inspect", "Packet dissection fields parser", ("tshark", "-r", str(FIXTURES / "sample.pcap"), "-T", "fields", "-e", "frame.number", "-e", "ip.src"), _parse_tshark),
        ToolAdapter("editcap", "editcap", "traffic", "traffic_pcap_inspect", "PCAP format conversion verification", ("editcap", "-F", "pcap", str(FIXTURES / "sample.pcap"), "/tmp/fieldops_editcap.pcap"), _parse_file_created(Path("/tmp/fieldops_editcap.pcap"))),
        ToolAdapter("reordercap", "reordercap", "traffic", "traffic_pcap_inspect", "PCAP frame ordering verification", ("reordercap", str(FIXTURES / "sample.pcap"), "/tmp/fieldops_reorder.pcap"), _parse_nonempty),
        ToolAdapter("mergecap", "mergecap", "traffic", "traffic_pcap_inspect", "PCAP merge verification", ("mergecap", "-w", "/tmp/fieldops_merge.pcap", str(FIXTURES / "sample.pcap"), str(FIXTURES / "sample.pcap")), _parse_file_created(Path("/tmp/fieldops_merge.pcap"))),
        ToolAdapter("text2pcap", "text2pcap", "traffic", "traffic_pcap_inspect", "Hex dump to PCAP conversion", ("text2pcap", "-q", str(FIXTURES / "sample.hex"), "/tmp/fieldops_t2p.pcap"), _parse_file_created(Path("/tmp/fieldops_t2p.pcap"))),

        # Security & Reporting (4 functional)
        ToolAdapter("yara", "yara", "security", "security_and_reporting", "YARA rule match on local fixture", ("yara", str(FIXTURES / "sample.yara"), str(FIXTURES / "sample.txt")), _parse_yara),
        ToolAdapter("jq", "jq", "reporting", "security_and_reporting", "JSON query and extraction", ("jq", "-r", ".project", str(FIXTURES / "sample.json")), _parse_jq),
        ToolAdapter("sqlite3", "sqlite3", "reporting", "security_and_reporting", "SQLite in-memory query execution", ("sqlite3", ":memory:", "select 42;"), _parse_sqlite),
        ToolAdapter("pytest", "pytest", "devsecops", "security_and_reporting", "Test suite collection check", ("pytest", "--collect-only", "-q"), _parse_pytest),

        # Version-only / Callable (honestly classified as CALLABLE, NOT FUNCTIONAL)
        ToolAdapter("whois", "whois", "network", "network_baseline", "WHOIS binary availability check", ("whois", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("hdparm", "hdparm", "hardware", "hardware_extended", "hdparm availability check", ("hdparm", "-V"), _parse_version_only, version_check_only=True),
        ToolAdapter("parted", "parted", "hardware", "hardware_extended", "parted availability check", ("parted", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("bluetoothctl", "bluetoothctl", "wireless", "wireless_inventory", "bluetoothctl availability check", ("bluetoothctl", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("rifiuti2", "rifiuti2", "forensics", "forensics_triage", "rifiuti2 availability check", ("rifiuti2", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("ewfinfo", "ewfinfo", "forensics", "forensics_triage", "ewfinfo availability check", ("ewfinfo", "-V"), _parse_version_only, version_check_only=True),
        ToolAdapter("upx", "upx", "firmware", "firmware_inspect", "upx availability check", ("upx", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("apktool", "apktool", "firmware", "firmware_inspect", "apktool availability check", ("apktool", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("jadx", "jadx", "firmware", "firmware_inspect", "jadx availability check", ("jadx", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("lynis", "lynis", "security", "security_and_reporting", "lynis availability check", ("lynis", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("clamscan", "clamscan", "security", "security_and_reporting", "clamscan availability check", ("clamscan", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("aide", "aide", "security", "security_and_reporting", "aide availability check", ("aide", "--version"), _parse_version_only, version_check_only=True),
        ToolAdapter("rkhunter", "rkhunter", "security", "security_and_reporting", "rkhunter availability check", ("rkhunter", "--version"), _parse_version_only, version_check_only=True),
    ]
