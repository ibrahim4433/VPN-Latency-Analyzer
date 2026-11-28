# Bulk OpenVPN Import for Linux NetworkManager (`nmcli`)

If you want to import multiple `.ovpn` profiles into Linux NetworkManager (`nmcli`) with saved credentials:

```bash
#!/usr/bin/env bash
set -euo pipefail

VPN_DIR="${1:-./configs/ovpn}"
VPN_USER="${VPN_USER:?Set VPN_USER environment variable}"
VPN_PASS="${VPN_PASS:?Set VPN_PASS environment variable}"

shopt -s nullglob
for file in "$VPN_DIR"/*.ovpn; do
    echo "Importing: $file"
    OUTPUT=$(nmcli connection import type openvpn file "$file")
    UUID=$(echo "$OUTPUT" | grep -oP '(?<=\().*(?=\))')
    if [ -n "$UUID" ]; then
        nmcli connection modify "$UUID" +vpn.data username="$VPN_USER"
        nmcli connection modify "$UUID" +vpn.secrets password="$VPN_PASS"
        nmcli connection modify "$UUID" +vpn.data password-flags=0
        echo "  -> Configured ($UUID)"
    fi
done
```

### Troubleshooting

- **Prompted for password on connect:** Enforce stored secrets (`password-flags=0`):
  ```bash
  nmcli -f uuid,type connection show | awk '$2=="vpn"{print $1}' | xargs -I {} nmcli connection modify {} +vpn.data password-flags=0
  ```
- **Remove all imported VPN profiles:**
  ```bash
  nmcli -f uuid,type connection show | awk '$2=="vpn"{print $1}' | xargs -r nmcli connection delete
  ```
