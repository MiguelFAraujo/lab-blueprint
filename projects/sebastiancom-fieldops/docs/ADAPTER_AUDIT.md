# Auditoria Funcional dos Adaptadores — Missão 004

- **Integrações funcionais validadas (`VALIDATED`)**: `46`
- **Apenas invocáveis / verificação de versão (`CALLABLE`)**: `13`
- **Bloqueadas / com falha (`BLOCKED`)**: `0`

## Adaptadores Funcionais Validados

| ID | Categoria | Objetivo | Duração | Resultado Parseado |
|---|---|---|---|---|
| `uname` | system | Kernel and OS identification | 0.002s | `{"line_count": 1, "preview": "Linux kali 7.2.15+kali-amd64 #1 SMP PREEMPT_DYNAMI` |
| `lscpu` | hardware | CPU architecture and core parser | 0.005s | `{"architecture": "x86_64", "model_name": "Intel(R) Core(TM) i5-2410M CPU @ 2.30G` |
| `free` | hardware | Memory capacity and usage parser | 0.004s | `{"total_mb": 7797, "used_mb": 3423, "available_mb": 4374}` |
| `lsblk` | hardware | Block devices JSON parser | 0.012s | `{"device_count": 2, "devices": ["sda", "sdb"]}` |
| `df` | storage | Filesystem capacity parser | 0.002s | `{"filesystem_count": 8}` |
| `findmnt` | hardware | Mountpoints JSON parser | 0.003s | `{"keys": ["filesystems"]}` |
| `lspci` | hardware | PCI devices inventory | 0.027s | `{"line_count": 13, "preview": "00:00.0 Host bridge: Intel Corporation 2nd Genera` |
| `lsusb` | hardware | USB buses and devices inventory | 0.01s | `{"line_count": 5, "preview": "Bus 001 Device 001: ID 1d6b:0002 Linux Foundation ` |
| `sensors` | hardware | Hardware temperature sensors JSON | 0.005s | `{"keys": ["acpitz-acpi-0", "coretemp-isa-0000", "BAT1-acpi-0"]}` |
| `udisksctl` | hardware | Block drives status | 0.021s | `{"line_count": 4, "preview": "MODEL                     REVISION  SERIAL        ` |
| `smartctl` | hardware | SMART capable device scanner | 0.022s | `{"scanned_devices": ["/dev/sda", "/dev/sdb"]}` |
| `ip` | network | Network interfaces JSON parser | 0.005s | `{"interfaces": ["lo", "eth0", "wlan0", "docker0", "tailscale0"]}` |
| `dig` | network | Local DNS resolution check | 0.036s | `{"line_count": 1, "preview": "127.0.0.1"}` |
| `host` | network | Local host lookup | 0.437s | `{"line_count": 2, "preview": "localhost has address 127.0.0.1"}` |
| `traceroute` | network | Local loopback hop trace | 0.003s | `{"line_count": 2, "preview": "traceroute to 127.0.0.1 (127.0.0.1), 2 hops max, 6` |
| `ethtool` | hardware | NIC driver and version inspection | 0.003s | `{"driver": "atl1c", "version": "7.2.15+kali-amd64"}` |
| `iw` | wireless | Wireless interface inventory | 0.006s | `{"wireless_interfaces": ["wlan0"]}` |
| `rfkill` | wireless | Wireless kill-switch JSON state | 0.012s | `{"rfkill_count": 2, "types": ["wlan", "wlan"]}` |
| `btmgmt` | wireless | Bluetooth controller index info | 0.003s | `{"summary": "Index list with 0 items"}` |
| `file` | forensics | File magic type identification | 0.01s | `{"mime_description": "ASCII text"}` |
| `strings` | forensics | ASCII strings extraction | 0.002s | `{"strings_count": 2}` |
| `xxd` | forensics | Hexadecimal dump inspection | 0.003s | `{"line_count": 2, "preview": "00000000: 5365 6261 7374 6961 6e43 6f6d 2046 6965 ` |
| `sha256sum` | reporting | SHA-256 cryptographic hash | 0.004s | `{"sha256": "bc141ca3e56ccfd4ff90772692fc8f20c3384e5bf71ab67a9dfb16da53ca0c06"}` |
| `hashdeep` | forensics | Recursive MD5/SHA256 audit | 0.006s | `{"line_count": 6, "preview": "%%%% HASHDEEP-1.0"}` |
| `ssdeep` | forensics | Context-triggered piecewise hash | 0.006s | `{"line_count": 2, "preview": "ssdeep,1.1--blocksize:hash:hash,filename"}` |
| `exiftool` | forensics | PDF metadata JSON extraction | 0.362s | `{"file_type": "PDF", "page_count": 1}` |
| `7z` | forensics | Archive content listing | 0.007s | `{"archive_verified": true}` |
| `pdfid` | forensics | PDF structural tag scanner | 0.399s | `{"pdf_header_detected": true}` |
| `pdf-parser` | forensics | PDF object statistics parser | 0.391s | `{"stats_parsed": true}` |
| `binwalk` | forensics | Embedded signature scanner | 2.02s | `{"line_count": 4, "preview": "DECIMAL       HEXADECIMAL     DESCRIPTION"}` |
| `binwalk3` | forensics | Binwalk v3 signature scanner | 0.011s | `{"line_count": 7, "preview": "/home/kali/projetos/fieldops-work/projects/sebasti` |
| `readelf` | firmware | ELF header inspection | 0.002s | `{"machine": "Advanced Micro Devices X86-64"}` |
| `objdump` | firmware | Binary format header inspection | 0.004s | `{"header_parsed": true}` |
| `r2` | firmware | Radare2 binary metadata extraction | 0.086s | `{"bintype_parsed": true}` |
| `gdb` | firmware | GDB batch target symbol inspection | 0.264s | `{"entry_point_parsed": true}` |
| `capinfos` | traffic | PCAP metadata and packet count | 0.011s | `{"packets_parsed": true}` |
| `captype` | traffic | PCAP file format detector | 0.009s | `{"capture_type": "/home/kali/projetos/fieldops-work/projects/sebastiancom-fieldo` |
| `tshark` | traffic | Packet dissection fields parser | 0.217s | `{"packet_rows": 1, "first_row": "1\t127.0.0.1"}` |
| `editcap` | traffic | PCAP format conversion verification | 0.009s | `{"output_bytes": 82, "note": ""}` |
| `reordercap` | traffic | PCAP frame ordering verification | 0.009s | `{"line_count": 1, "preview": "1 frames, 0 out of order"}` |
| `mergecap` | traffic | PCAP merge verification | 0.01s | `{"output_bytes": 580, "note": ""}` |
| `text2pcap` | traffic | Hex dump to PCAP conversion | 0.068s | `{"output_bytes": 408, "note": "-------------------------"}` |
| `yara` | security | YARA rule match on local fixture | 0.012s | `{"matched_rule": "FieldOpsSampleRule"}` |
| `jq` | reporting | JSON query and extraction | 0.006s | `{"project": "SebastianCom FieldOps"}` |
| `sqlite3` | reporting | SQLite in-memory query execution | 0.006s | `{"query_result": 42}` |
| `pytest` | devsecops | Test suite collection check | 1.193s | `{"collected_tests": 3}` |

## Ferramentas Apenas Invocáveis (`CALLABLE` — Pendentes de Integração Funcional)

| ID | Categoria | Motivo / Estado |
|---|---|---|
| `whois` | network | Apenas checagem de versão (`--version`/`-V`) |
| `hdparm` | hardware | Apenas checagem de versão (`--version`/`-V`) |
| `parted` | hardware | Apenas checagem de versão (`--version`/`-V`) |
| `bluetoothctl` | wireless | Apenas checagem de versão (`--version`/`-V`) |
| `rifiuti2` | forensics | Apenas checagem de versão (`--version`/`-V`) |
| `ewfinfo` | forensics | Apenas checagem de versão (`--version`/`-V`) |
| `upx` | firmware | Apenas checagem de versão (`--version`/`-V`) |
| `apktool` | firmware | Apenas checagem de versão (`--version`/`-V`) |
| `jadx` | firmware | Apenas checagem de versão (`--version`/`-V`) |
| `lynis` | security | Apenas checagem de versão (`--version`/`-V`) |
| `clamscan` | security | Apenas checagem de versão (`--version`/`-V`) |
| `aide` | security | Apenas checagem de versão (`--version`/`-V`) |
| `rkhunter` | security | Apenas checagem de versão (`--version`/`-V`) |
