"""Check optional packages before installing; never upgrade pip or install globally."""
import argparse
import importlib
import importlib.metadata as metadata
import re
import subprocess
import sys

# Only the legacy QR feature needs an external package in supported commands.
REQUIREMENTS = [("qrcode", "qrcode", "7.4.2")]

def version_tuple(value):
    match = re.match(r"(\d+(?:\.\d+)*)", value)
    return tuple(map(int, match.group(1).split("."))) if match else ()

def missing():
    result = []
    for dist, module, minimum in REQUIREMENTS:
        spec = f"{dist}>={minimum}"
        try:
            installed = metadata.version(dist)
            if version_tuple(installed) < version_tuple(minimum):
                raise ValueError(f"versió {installed} inferior a {minimum}")
            importlib.import_module(module)
            print(f"[OK] {dist} {installed}: ja instal·lat")
        except (ImportError, ValueError, metadata.PackageNotFoundError) as exc:
            print(f"[FALTA] {spec}: {exc}")
            result.append(spec)
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    pending = missing()
    if not pending:
        return 0
    if args.check:
        return 1
    if sys.prefix == sys.base_prefix:
        print("Error: la instal·lació requereix un entorn virtual.", file=sys.stderr)
        return 1
    subprocess.run([sys.executable, "-m", "pip", "install", *pending], check=True)
    # Fresh process avoids metadata/import caches.
    return subprocess.call([sys.executable, __file__, "--check"])

if __name__ == "__main__":
    sys.exit(main())
