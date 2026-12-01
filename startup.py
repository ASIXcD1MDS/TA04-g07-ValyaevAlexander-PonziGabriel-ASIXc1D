#!/usr/bin/env python3
"""TA04: arranque y dependencias sin Bash (Windows, Linux y macOS)."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src'))
from check_dependencies import PAQUETES, preparar_entorno, python_proyecto


def ejecutar(python, *args):
    return subprocess.call([str(python), *map(str, args)])


def main():
    if sys.version_info < (3, 10):
        print('Instala Python 3.10 o superior.', file=sys.stderr)
        return 1
    ordenes = ('setup', 'deps', 'download', 'convert', 'console', 'legacy-console',
               'json', 'qr', 'qr-display', 'web', 'serve', 'serve-demo', 'help')
    parser = argparse.ArgumentParser(description='TA04: arranque multiplataforma')
    parser.add_argument('orden', choices=ordenes, nargs='?', default='setup')
    parser.add_argument('args', nargs=argparse.REMAINDER)
    opts = parser.parse_args()
    orden, args = opts.orden, opts.args
    try:
        if orden == 'help':
            parser.print_help()
            return 0
        if orden == 'setup':
            if args not in ([], ['--all'], ['--with-qr'], ['--core']):
                parser.error('setup admite --all, --with-qr o --core')
            if args == ['--core']:
                print('[OK] Python y biblioteca estándar preparados.')
            else:
                preparar_entorno(('qrcode',) if args == ['--with-qr'] else tuple(PAQUETES))
                print('[OK] Dependencias preparadas.')
            return 0
        if orden in ('deps', 'qr', 'qr-display'):
            if orden == 'qr' and args:
                parser.error('qr no admite argumentos')
            nombres = (args or list(PAQUETES)) if orden == 'deps' else ['qrcode']
            if any(n not in PAQUETES for n in nombres):
                parser.error('Paquete desconocido')
            python = preparar_entorno(nombres)
            if orden == 'qr-display':
                return ejecutar(python, ROOT / 'src/TA04_3_procesar_xml.py', '--qr', *args)
            return 0
        python = python_proyecto()
        scripts = {'download': 'TA04_1_descargar_csv.py', 'convert': 'TA04_2_csv_to_xml.py',
                   'console': 'TA04_3_procesar_xml.py', 'legacy-console': 'TA04_3_procesar_xml.py',
                   'json': 'TA04_4_incidencies.py'}
        if orden in scripts:
            return ejecutar(python, ROOT / 'src' / scripts[orden], *args)
        if orden in ('web', 'serve'):
            code = ejecutar(python, ROOT / 'src/TA04_3_procesar_xml.py', '--generate-web', *args)
            if code or orden == 'web':
                return code
            return ejecutar(python, '-m', 'http.server', '8000', '--bind', '127.0.0.1', '--directory', ROOT / 'local-web')
        if orden == 'serve-demo':
            return ejecutar(python, '-m', 'http.server', '8000', '--bind', '127.0.0.1', '--directory', ROOT)
    except (OSError, RuntimeError, subprocess.SubprocessError) as err:
        print(f'[ERROR] {err}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == '__main__':
    sys.exit(main())
