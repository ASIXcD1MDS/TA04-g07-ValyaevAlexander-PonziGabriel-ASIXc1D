"""Auxiliar compartido TA04: comprueba módulos externos y llama a startup.sh si faltan."""
import argparse
import importlib
import importlib.metadata
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PAQUETES = {"requests": ("requests", "2.31.0"), "faker": ("faker", "20.0.0"), "qrcode": ("qrcode", "7.4.2"), "browser-cookie3": ("browser_cookie3", "0.19.1")}

def version(v):
    import re
    m = re.match(r"\d+(?:\.\d+)*", v)
    return tuple(int(x) for x in m.group().split(".")) if m else ()

def faltantes(nombres):
    pendientes = []
    for nombre in nombres:
        modulo, minimo = PAQUETES[nombre]
        try:
            if version(importlib.metadata.version(nombre)) < version(minimo):
                raise ImportError("versión antigua")
            importlib.import_module(modulo)
        except (ImportError, OSError, importlib.metadata.PackageNotFoundError):
            pendientes.append(f"{nombre}>={minimo}")
    return pendientes

def asegurar(*nombres):
    if not faltantes(nombres):
        return
    if os.environ.get("TA04_BOOTSTRAP") == "1":
        raise SystemExit("No se pudieron cargar las dependencias después de startup.sh")
    try:
        subprocess.run(["bash", str(ROOT / "startup.sh"), "deps", *nombres], check=True)
    except (OSError, subprocess.CalledProcessError) as err:
        raise SystemExit(f"No se pudieron instalar dependencias con startup.sh: {err}")
    python = ROOT / (".venv/Scripts/python.exe" if os.name == "nt" else ".venv/bin/python")
    if not python.is_file():
        python = Path(sys.executable)
    env = dict(os.environ, TA04_BOOTSTRAP="1")
    raise SystemExit(subprocess.call([str(python), *sys.argv], env=env))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("paquetes", nargs="*")
    args = parser.parse_args()
    nombres = args.paquetes or list(PAQUETES)
    if any(n not in PAQUETES for n in nombres):
        parser.error("Paquete desconocido")
    pendientes = faltantes(nombres)
    if not pendientes:
        print("[OK] Dependencias disponibles:", ", ".join(nombres))
        return 0
    if args.check:
        print("[FALTA]", ", ".join(pendientes))
        return 1
    if sys.prefix == sys.base_prefix:
        parser.error("La instalación requiere un entorno virtual")
    subprocess.run([sys.executable, "-m", "pip", "install", *pendientes], check=True)
    return subprocess.call([sys.executable, __file__, "--check", *nombres])

if __name__ == "__main__":
    sys.exit(main())
