#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
if [ ! -x .venv/bin/python ]; then
  echo 'Run ./setup.sh first.'
  exit 1
fi
echo 'AirLab: http://127.0.0.1:8766 — Ctrl+C stops the server and releases Bluetooth.'
exec .venv/bin/python -m uvicorn airlab.server:app --host 127.0.0.1 --port 8766
