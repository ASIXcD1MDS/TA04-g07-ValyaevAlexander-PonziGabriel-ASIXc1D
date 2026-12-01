"""Comprobación e instalación bajo demanda mediante startup.py, sin Bash."""
import argparse
import importlib
import importlib.metadata
import os
from pathlib import Path
import re
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]
PAQUETES = {"requests": ("requests", "2.31.0"), "faker": ("faker", "20.0.0"),
            "qrcode": ("qrcode", "7.4.2"), "browser-cookie3": ("browser_cookie3", "0.19.1")}


def version(v):
    m = re.match(r"\d+(?:\.\d+)*", v)
    return tuple(int(x) for x in m.group().split(".")) if m else ()


def faltantes(nombres):
    pendientes = []
    for nombre in nombres:
        modulo, minimo = PAQUETES[nombre]
        try:
            actual = version(importlib.metadata.version(nombre))
            requerido = version(minimo)
            longitud = max(len(actual), len(requerido))
            if actual + (0,) * (longitud - len(actual)) < requerido + (0,) * (longitud - len(requerido)):
                raise ImportError("versión antigua")
            importlib.import_module(modulo)
        except (ImportError, OSError, importlib.metadata.PackageNotFoundError):
            pendientes.append(f"{nombre}>={minimo}")
    return pendientes


def ruta_venv():
    return ROOT / ('.venv/Scripts/python.exe' if os.name == 'nt' else '.venv/bin/python')


def python_proyecto():
    """Respeta un entorno activo; si no, usa el .venv del proyecto si existe."""
    if sys.prefix != sys.base_prefix:
        return Path(sys.executable)
    python = ruta_venv()
    return python if python.is_file() else Path(sys.executable)


def comprobar_en(python, nombres):
    if python == Path(sys.executable):
        return not faltantes(nombres)
    return subprocess.run([str(python), __file__, '--check', *nombres]).returncode == 0


def preparar_entorno(nombres):
    """Motor de startup: crea un entorno virtual solo si hace falta instalar."""
    nombres = tuple(nombres)
    python = python_proyecto()
    if comprobar_en(python, nombres):
        print('[OK] Dependencias disponibles:', ', '.join(nombres), flush=True)
        return python
    if python == Path(sys.executable) and sys.prefix == sys.base_prefix:
        # Si el entorno del proyecto procede de otro SO, no sobrescribirlo a ciegas.
        carpeta = ROOT / '.venv'
        if (carpeta / 'pyvenv.cfg').exists() and not ruta_venv().is_file():
            raise RuntimeError('El .venv no es válido en este sistema. Renómbralo o elimínalo y vuelve a ejecutar startup.py.')
        print('[TA04] Creando entorno virtual .venv...', flush=True)
        try:
            venv.EnvBuilder(with_pip=True).create(carpeta)
        except (OSError, subprocess.SubprocessError) as err:
            raise RuntimeError('No se pudo crear .venv. En Debian/Ubuntu comprueba python3-venv; en otros sistemas, Python y ensurepip.') from err
        python = ruta_venv()
    subprocess.run([str(python), __file__, *nombres], check=True)
    return python


def preparar(*nombres):
    """Llama a startup solo cuando falta algo y devuelve un Python preparado."""
    if not faltantes(nombres):
        return Path(sys.executable)
    print('[TA04] Faltan dependencias. Ejecutando startup.py...', flush=True)
    subprocess.run([sys.executable, str(ROOT / 'startup.py'), 'deps', *nombres], check=True)
    python = python_proyecto()
    # Si la instalación se hizo en el mismo intérprete, comprobar en otro proceso.
    subprocess.run([str(python), __file__, '--check', *nombres], check=True)
    return python


def asegurar(*nombres):
    """Para scripts: si faltan módulos, prepara y relanza con los mismos argumentos."""
    if not faltantes(nombres):
        return
    if os.environ.get('TA04_BOOTSTRAP') == '1':
        raise SystemExit('No se pudieron cargar las dependencias después de startup.py')
    try:
        python = preparar(*nombres)
        env = dict(os.environ, TA04_BOOTSTRAP='1')
        raise SystemExit(subprocess.call([str(python), *sys.argv], env=env))
    except (OSError, RuntimeError, subprocess.SubprocessError) as err:
        raise SystemExit(f'No se pudieron instalar dependencias con startup.py: {err}') from err


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('paquetes', nargs='*')
    args = parser.parse_args()
    nombres = args.paquetes or list(PAQUETES)
    if any(n not in PAQUETES for n in nombres):
        parser.error('Paquete desconocido')
    pendientes = faltantes(nombres)
    if not pendientes:
        print('[OK] Dependencias disponibles:', ', '.join(nombres), flush=True)
        return 0
    if args.check:
        print('[FALTA]', ', '.join(pendientes), flush=True)
        return 1
    if sys.prefix == sys.base_prefix:
        parser.error('La instalación requiere un entorno virtual; ejecuta startup.py deps')
    try:
        subprocess.run([sys.executable, '-m', 'pip', '--version'], check=True, stdout=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        subprocess.run([sys.executable, '-m', 'ensurepip', '--upgrade'], check=True)
    print('[TA04] Instalando:', ', '.join(pendientes), flush=True)
    subprocess.run([sys.executable, '-m', 'pip', 'install', *pendientes], check=True)
    return subprocess.call([sys.executable, __file__, '--check', *nombres])


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError) as err:
        print(f'[ERROR] Instalación de dependencias: {err}. Comprueba Internet y pip.', file=sys.stderr)
        sys.exit(1)
