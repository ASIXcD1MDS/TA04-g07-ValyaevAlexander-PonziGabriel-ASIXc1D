#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# Preserve paths passed relative to the caller's working directory.
if command -v python3 >/dev/null 2>&1; then PY=python3; elif command -v python >/dev/null 2>&1; then PY=python; else echo 'Error: instal·la Python 3.10 o superior.' >&2; exit 1; fi
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else "Cal Python 3.10 o superior")'
cmd="${1:-setup}"
if [[ $# -gt 0 ]]; then shift; fi
if [[ "$cmd" == help || "$cmd" == --help || "$cmd" == -h ]]; then
  echo 'Ús: startup.sh [setup|demo|console|web|serve|qr|legacy-console|test] [opcions]'; exit 0
fi
# Reuse installed system packages; install missing optional dependencies only inside .venv.
# Core Python processing uses the standard library and does not need pip or Internet.
P="$PY"
if [[ -x "$ROOT/.venv/bin/python" ]]; then P="$ROOT/.venv/bin/python"; elif [[ -x "$ROOT/.venv/Scripts/python.exe" ]]; then P="$ROOT/.venv/Scripts/python.exe"; fi
"$P" -c 'import argparse,csv,json,statistics,xml.etree.ElementTree; print("[OK] Python i biblioteca estàndard")'
ensure_qr() {
  if "$P" "$ROOT/src/check_dependencies.py" --check; then return; fi
  if [[ "$P" == "$PY" ]]; then
    echo '[INFO] Creant entorn virtual local per a les dependències opcionals...'
    "$PY" -m venv --system-site-packages "$ROOT/.venv" || { echo 'No s’ha pogut crear .venv. A Debian/Ubuntu pot caldre python3-venv.' >&2; return 1; }
    if [[ -x "$ROOT/.venv/bin/python" ]]; then P="$ROOT/.venv/bin/python"; else P="$ROOT/.venv/Scripts/python.exe"; fi
  fi
  "$P" "$ROOT/src/check_dependencies.py"
}
# Public archive starts immediately using demo; private archive defaults to the original XML.
DATA="$ROOT/data/incidencies.xml"; [[ -f "$DATA" ]] || DATA="$ROOT/demo/incidencies.xml"
# Do not override a user-supplied XML, including positional paths.
args_have_input() {
  local x skip=0
  for x in "$@"; do
    if ((skip)); then skip=0; continue; fi
    case "$x" in
      -f|--fitxer|--fitxer=*|-f?*) return 0;;
      --dept|--equip|--cat|--idioma|--cerca|--id|--csv|--json|--json-mode) skip=1;;
      -*) ;; *) return 0;;
    esac
  done
  return 1
}
case "$cmd" in
  setup) if [[ "${1:-}" == --with-qr ]]; then ensure_qr; fi; echo '[OK] Preparat. Ordres: demo, console, web, publish, serve, test, qr.' ;;
  demo) "$P" "$ROOT/src/incidencies.py" -f "$ROOT/demo/incidencies.xml" --generate-web --demo ;;
  console) if args_have_input "$@"; then "$P" "$ROOT/src/incidencies.py" "$@"; else "$P" "$ROOT/src/incidencies.py" -f "$DATA" "$@"; fi ;;
  web) if args_have_input "$@"; then "$P" "$ROOT/src/incidencies.py" --generate-web "$@"; elif [[ "$DATA" == "$ROOT/demo/incidencies.xml" ]]; then "$P" "$ROOT/src/incidencies.py" -f "$DATA" --generate-web --demo "$@"; else "$P" "$ROOT/src/incidencies.py" -f "$DATA" --generate-web "$@"; fi ;;
  publish) [[ -f "$ROOT/data/incidencies.xml" ]] || { echo "Falta data/incidencies.xml (font de les incidències)." >&2; exit 1; }; "$P" "$ROOT/src/incidencies.py" -f "$ROOT/data/incidencies.xml" --public-web ;;
  serve) echo 'http://127.0.0.1:8000/'; "$P" -m http.server 8000 --bind 127.0.0.1 --directory "$ROOT/web" ;;
  qr) ensure_qr ;;
  legacy-console) ensure_qr; "$P" "$ROOT/src/procesar_xml.py" "${1:-$DATA}" ;;
  test) "$P" "$ROOT/tests/test_json.py" ;;
  *) echo 'Ordre desconeguda. Usa startup.sh help.' >&2; exit 2 ;;
esac
