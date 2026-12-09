#!/usr/bin/env bash
set -euo pipefail
cfg=/etc/portal-https/Caddyfile
backup=/etc/portal-https/Caddyfile.before-crossborder
candidate=/etc/portal-https/Caddyfile.crossborder-new
proc=/usr/local/bin/portal-caddy

curl --silent --fail http://127.0.0.1:18100/healthz >/dev/null
if grep -Fq 'handle_path /crossborder/*' "$cfg"; then
  exit 0
fi
if grep -Fq '/crossborder' "$cfg" || [[ -e "$backup" ]]; then
  echo "Crossborder path or rollback file already exists; check the configuration." >&2
  exit 1
fi

cp -p "$cfg" "$candidate"
python3 - "$candidate" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text()
anchor = "https://101.201.108.202 {\n"
if text.count(anchor) != 1:
    raise SystemExit("Existing HTTPS site could not be identified")
block = """    redir /crossborder /crossborder/ 308
    handle_path /crossborder/* {
        reverse_proxy 127.0.0.1:18100 {
            flush_interval -1
        }
    }
"""
path.write_text(text.replace(anchor, anchor + block, 1))
PY

validation=(
  --quiet --wait --pipe --collect
  --property=EnvironmentFile=/etc/tablet-file-agent.library-key
  "$proc" validate --adapter caddyfile --config "$candidate"
)
systemd-run "${validation[@]}"
cp -p "$cfg" "$backup"
mv -f "$candidate" "$cfg"

health=(--silent --fail --max-time 10 --retry 3 --retry-connrefused)
if systemctl restart portal-https && curl "${health[@]}" -k https://101.201.108.202/crossborder/healthz; then
  exit 0
fi

cp -p "$backup" "$cfg"
systemctl restart portal-https
echo "Crossborder route failed health check; restored the earlier Caddy configuration." >&2
exit 1
