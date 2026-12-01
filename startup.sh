#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if command -v python3 >/dev/null 2>&1; then PY=python3; elif command -v python >/dev/null 2>&1; then PY=python; else echo 'Instala Python 3.10 o superior.' >&2; exit 1; fi
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else "Python 3.10 o superior")'
P="$PY"
select_python() {
  if [[ -x "$ROOT/.venv/bin/python" ]]; then P="$ROOT/.venv/bin/python"; elif [[ -x "$ROOT/.venv/Scripts/python.exe" ]]; then P="$ROOT/.venv/Scripts/python.exe"; fi
}
select_python
ensure() {
  if "$P" "$ROOT/src/check_dependencies.py" --check "$@"; then return; fi
  if [[ "$P" == "$PY" ]]; then
    "$PY" -m venv --system-site-packages "$ROOT/.venv" || { echo 'No se pudo crear .venv (en Debian/Ubuntu instala python3-venv).' >&2; return 1; }
    select_python
  fi
  "$P" "$ROOT/src/check_dependencies.py" "$@"
}
cmd="${1:-setup}"
if [[ $# -gt 0 ]]; then shift; fi
case "$cmd" in
  setup) if [[ "${1:-}" == --all ]]; then ensure; elif [[ "${1:-}" == --with-qr ]]; then ensure qrcode; fi; echo '[OK] Python y biblioteca estándar preparados.' ;;
  deps) ensure "$@" ;;
  download) "$P" "$ROOT/src/TA04_1_descargar_csv.py" "$@" ;;
  convert) "$P" "$ROOT/src/TA04_2_csv_to_xml.py" "$@" ;;
  console|legacy-console) "$P" "$ROOT/src/TA04_3_procesar_xml.py" "$@" ;;
  json) "$P" "$ROOT/src/TA04_4_incidencies.py" "$@" ;;
  qr) ensure qrcode ;;
  qr-display) ensure qrcode; "$P" "$ROOT/src/TA04_3_procesar_xml.py" --qr ;;
  web) "$P" "$ROOT/src/TA04_3_procesar_xml.py" --generate-web "$@" ;;
  serve) "$P" "$ROOT/src/TA04_3_procesar_xml.py" --generate-web "$@"; "$P" -m http.server 8000 --bind 127.0.0.1 --directory "$ROOT/local-web" ;;
  serve-demo) "$P" -m http.server 8000 --bind 127.0.0.1 --directory "$ROOT/web" ;;
  help|--help|-h) echo 'startup.sh [setup [--all|--with-qr]|deps|download|convert|console|json|qr|web|serve|serve-demo]' ;;
  *) echo 'Orden desconocida. Usa startup.sh help.' >&2; exit 2 ;;
esac
