#!/usr/bin/env bash
# Compatibilidad con los comandos anteriores. En Windows se usa startup.py.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if command -v python3 >/dev/null 2>&1; then
  exec python3 "$ROOT/startup.py" "$@"
elif command -v python >/dev/null 2>&1; then
  exec python "$ROOT/startup.py" "$@"
else
  echo 'Instala Python 3.10 o superior.' >&2
  exit 1
fi
