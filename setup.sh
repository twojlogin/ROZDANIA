#!/usr/bin/env bash
# ROZDANIA - przygotowanie srodowiska (stdlib-only, bez pip)
set -euo pipefail
cd "$(dirname "$0")"

echo "== ROZDANIA: sprawdzanie srodowiska =="

if ! command -v python3 >/dev/null 2>&1; then
  echo "BLAD: brak python3 w PATH"
  exit 1
fi

PYV="$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')"
echo "python3: $PYV"

python3 - <<'PY'
import sys
if sys.version_info < (3, 10):
    raise SystemExit("BLAD: wymagany Python >= 3.10 (uzyte typy str | None)")
print("wersja Pythona: OK")
PY

python3 - <<'PY'
# sprawdzenie zaleznosci (tylko stdlib)
mods = ["sqlite3", "json", "urllib.request", "http.server", "hashlib", "argparse"]
for m in mods:
    __import__(m)
print("moduly stdlib: OK (" + ", ".join(mods) + ")")
PY

mkdir -p dane/cache
echo "katalog dane/cache: OK"

python3 -m py_compile baza.py zrodla.py pobierz.py sprawdz.py eksportuj.py serwer.py weryfikuj.py
echo "kompilacja .py: OK"

echo
echo "Srodowisko gotowe."
echo "Brak zaleznosci zewnetrznych (nie potrzeba pip/venv)."
echo "Uruchom: ./pobierz.sh --platformy nes --limit-gier 10"
