#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
PORT=8770

PIDS="$(pgrep -f "$DIR/serwer.py|python3 $DIR/serwer.py" || true)"
if [ -z "$PIDS" ]; then
  # fallback: proces nasluchujacy na porcie
  if command -v ss >/dev/null 2>&1; then
    PIDS="$(ss -ltnp 2>/dev/null | grep ":$PORT " | sed -n 's/.*pid=\([0-9]\+\).*/\1/p' | sort -u | tr '\n' ' ' || true)"
  fi
fi

if [ -z "${PIDS// }" ]; then
  echo "ROZDANIA nie działa."
  exit 0
fi

echo "Zatrzymuję ROZDANIA ($PIDS)..."
kill $PIDS 2>/dev/null || true
sleep 1
STILL=""
for p in $PIDS; do
  if kill -0 "$p" 2>/dev/null; then STILL="$STILL $p"; fi
done
if [ -n "${STILL// }" ]; then
  echo "Wymuszam zatrzymanie:$STILL"
  kill -9 $STILL 2>/dev/null || true
fi
echo "Zatrzymane."
