#!/usr/bin/env bash
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
PORT=8770

PIDS="$(pgrep -f "$DIR/serwer.py|python3 serwer.py" || true)"
if [ -n "$PIDS" ]; then
  echo "ROZDANIA: DZIALA"
  echo "PID: $PIDS"
  echo "URL: http://127.0.0.1:$PORT"
  exit 0
fi

if command -v ss >/dev/null 2>&1 && ss -ltnp 2>/dev/null | grep -q ":$PORT "; then
  echo "ROZDANIA: port $PORT zajety (ale nie znaleziono procesu serwer.py)"
  ss -ltnp 2>/dev/null | grep ":$PORT " || true
  exit 0
fi

echo "ROZDANIA: NIE DZIALA"
exit 1
