#!/usr/bin/env bash

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

NEWEST_OVPN_DIR=""
if [ -d "$REPO_ROOT/configs" ]; then
    NEWEST_OVPN_DIR=$(find "$REPO_ROOT/configs" -maxdepth 1 -type d -name "ovpn*" | sort -r | head -n 1)
fi
VPN_DIR="${NEWEST_OVPN_DIR:-$REPO_ROOT/configs/ovpn}"
LOG_DIR="${LOG_DIR:-$REPO_ROOT/logs/openvpn}"
RESULTS_FILE="${RESULTS_FILE:-$REPO_ROOT/logs/vpn_benchmark_results_linux.csv}"
PASS_FILE="${PASS_FILE:-$REPO_ROOT/pass.txt}"
TEST_FILE_SIZE="${TEST_FILE_SIZE:-5000000}"
TIMEOUT="${TIMEOUT:-12}"

mkdir -p "$LOG_DIR" "$(dirname "$RESULTS_FILE")"

if [ ! -d "$VPN_DIR" ]; then
    echo "ERROR: VPN config directory does not exist: $VPN_DIR"
    echo "Place your .ovpn files in configs/ovpn/ or run tools/generate_ovpn.py first."
    exit 1
fi

missing_deps=()
for cmd in openvpn curl ping ip bc dos2unix; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        missing_deps+=("$cmd")
    fi
done

if [ ${#missing_deps[@]} -ne 0 ]; then
    echo "Missing dependencies: ${missing_deps[*]}. Attempting Debian/Ubuntu install..."
    packages=()
    for cmd in "${missing_deps[@]}"; do
        case "$cmd" in
            openvpn) packages+=("openvpn") ;;
            curl) packages+=("curl") ;;
            ping) packages+=("iputils-ping") ;;
            ip) packages+=("iproute2") ;;
            bc) packages+=("bc") ;;
            dos2unix) packages+=("dos2unix") ;;
        esac
    done

    sudo apt-get update && sudo apt-get install -y "${packages[@]}"
fi

shopt -s nullglob
ovpn_files=("$VPN_DIR"/*.ovpn)
if [ ${#ovpn_files[@]} -eq 0 ]; then
    echo "ERROR: No .ovpn files found in $VPN_DIR"
    exit 1
fi

dos2unix -q "${ovpn_files[@]}" 2>/dev/null || true

echo "=========================================="
echo "    VPN LATENCY ANALYZER - LINUX"
echo "=========================================="
echo "Found ${#ovpn_files[@]} configuration files in $VPN_DIR"
echo "------------------------------------------"

echo "VPN_Name,Status,Ping_ms,Download_Mbps" > "$RESULTS_FILE"

for config in "${ovpn_files[@]}"; do
    config_name="$(basename "$config")"
    log_file="$LOG_DIR/${config_name}.runtime.log"
    rm -f "$log_file"
    echo -n "Testing: $config_name ... "

    timeout_seconds=$((TIMEOUT + 6))
    ovpn_cmd=(sudo openvpn --config "$config" --connect-timeout "$TIMEOUT" --log "$log_file")
    if [ -f "$PASS_FILE" ]; then
        ovpn_cmd+=(--auth-user-pass "$PASS_FILE")
    fi

    "${ovpn_cmd[@]}" &
    OPENVPN_PID=$!

    connected=false
    start_time=$(date +%s)
    while [ $(( $(date +%s) - start_time )) -lt "$timeout_seconds" ]; do
        if grep -q "Initialization Sequence Completed" "$log_file" 2>/dev/null; then
            connected=true
            break
        fi
        sleep 0.5
    done

    if [ "$connected" = true ]; then
        ping_res=$(ping -c 2 -W 2 8.8.8.8 | tail -1 | awk -F '/' '{print $5}')
        [ -z "$ping_res" ] && ping_res="999"

        speed_bps=$(curl -o /dev/null -s -w "%{speed_download}" --max-time 10 "https://speed.cloudflare.com/__down?bytes=$TEST_FILE_SIZE")
        if [ -z "$speed_bps" ] || [ "$speed_bps" = "0.000" ]; then
            speed_mbps="0"
        else
            speed_mbps=$(echo "scale=2; $speed_bps * 8 / 1000000" | bc -l)
        fi

        echo "UP ($speed_mbps Mbps | $ping_res ms)"
        echo "$config_name,UP,$ping_res,$speed_mbps" >> "$RESULTS_FILE"
    else
        echo "FAILED / TIMEOUT"
        echo "$config_name,TIMEOUT,999,0" >> "$RESULTS_FILE"
    fi

    sudo kill "$OPENVPN_PID" 2>/dev/null || true
    sleep 1
    sudo killall -9 openvpn 2>/dev/null || true
done

echo ""
echo "=========================================="
echo "    TOP RANKED PROFILES (BY SPEED & PING)"
echo "=========================================="
awk -F',' 'NR>1 && $2=="UP" {print $0}' "$RESULTS_FILE" | sort -t',' -k4,4nr -k3,3n | head -n 10
echo "------------------------------------------"
echo "Full CSV saved to: $RESULTS_FILE"
