# VPN Latency Analyzer

[![License: MIT](https://img.shields.io/badge/license-MIT-success.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-blue.svg)](#quick-start)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](#configuration-helpers)

An automated cross-platform toolkit for benchmarking batches of OpenVPN (`.ovpn`) server configurations, measuring round-trip latency and HTTPS download throughput, and ranking the fastest profiles on **Windows** and **Linux**.

---

## Features

- **Automated Multi-Profile Benchmarking:** Sequentially connects each `.ovpn` profile, verifies tunnel handshake completion, measures ping latency (`8.8.8.8`) and download throughput via Cloudflare (`https://speed.cloudflare.com`), then cleanly terminates the OpenVPN process.
- **Ranked Results & CSV Export:** Outputs standardized CSV reports (`VPN_Name,Status,Ping_ms,Download_Mbps`) and prints the top-performing servers ranked by speed and latency.
- **Config Splitting & Auth Normalization:** Includes Python CLI utilities (`tools/generate_ovpn.py` and `tools/fix.py`) to split multi-`<connection>` provider configs into standalone `.ovpn` files and normalize `auth-user-pass` paths.
- **Cross-Platform:** Native PowerShell runner for Windows (`vpn_tester.ps1`) and Bash runner for Linux (`vpn_tester.sh`), plus NetworkManager bulk-import instructions (`docs/LINUX_NMCLI_IMPORT.md`).

---

## Repository Structure

```text
VPN-Latency-Analyzer/
├── scripts/
│   ├── windows/
│   │   ├── vpn_tester.ps1          # Windows PowerShell OpenVPN benchmark & ranker
│   │   └── run_vpn_tester.bat      # Auto-elevating Windows launcher
│   └── linux/
│       └── vpn_tester.sh           # Linux Bash OpenVPN benchmark & ranker
├── tools/
│   ├── generate_ovpn.py            # Split multi-<connection> template into .ovpn files
│   └── fix.py                      # Batch-normalize auth-user-pass directives
├── tests/
│   └── test_tools.py               # Offline unit test suite for Python helpers
├── docs/
│   └── LINUX_NMCLI_IMPORT.md       # Sanitized Linux NetworkManager bulk-import guide
├── input/
│   └── auth.txt.example            # Example credentials template (never commit real creds)
├── pass.txt.example                # Example root credentials template
└── LICENSE                         # MIT License
```

---

## Requirements

### Windows
- **Windows 10 / 11** (Run as Administrator — the launcher auto-prompts)
- **OpenVPN Community Client** ([Download](https://openvpn.net/community-downloads/))
- **PowerShell 5.1+** and `curl.exe` (included in Windows 10/11)
- **Python 3.10+** *(for `tools/` helpers and unit tests)*

### Linux
- `openvpn`, `curl`, `iputils-ping`, `iproute2`, `bc`, `dos2unix`
- `sudo` privileges

---

## Quick Start

1. **Create your local credentials file (git-ignored):**
   ```powershell
   copy pass.txt.example pass.txt
   ```
   Edit `pass.txt` with your VPN username on line 1 and password on line 2. **Never commit real credentials.**

2. **Add your `.ovpn` profiles:**
   - Place `.ovpn` files inside `configs/ovpn/`, **or**
   - Split a multi-`<connection>` template from `input/default.txt`:
     ```bash
     python tools/generate_ovpn.py --input input/default.txt --auth input/auth.txt
     ```

3. **Run the benchmark:**
   - **Windows:**
     ```bat
     scripts\windows\run_vpn_tester.bat
     ```
   - **Linux:**
     ```bash
     bash scripts/linux/vpn_tester.sh
     ```

4. **Review results:**
   - Ranked summary is printed directly in the terminal.
   - Full CSV reports are saved under `logs/vpn_benchmark_results_windows.csv` or `logs/vpn_benchmark_results_linux.csv`.
   - Per-profile runtime logs are saved under `logs/openvpn/`.

---

## Configuration Helpers

Normalize `auth-user-pass` across the newest `configs/ovpn*` directory:

```bash
python tools/fix.py --pass-path /path/to/pass.txt
```

---

## Running Tests

Run the offline Python test suite:

```bash
python -m unittest discover -s tests -v
```

---

## License

Licensed under the [MIT License](LICENSE).
