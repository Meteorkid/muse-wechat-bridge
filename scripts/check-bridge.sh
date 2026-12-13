#!/usr/bin/env bash
# Read-only status check. Never prints tokens, message text or CDN params.
set -euo pipefail
: "${ILINK_DATA_DIR:?set ILINK_DATA_DIR}"
: "${ILINK_CLIENT:?set ILINK_CLIENT to ilink.py or ilink-client.py}"
python3 "$ILINK_CLIENT" doctor || true
python3 "$ILINK_CLIENT" health --offline || true
