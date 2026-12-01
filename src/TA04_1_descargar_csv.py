#!/usr/bin/env python3
"""TA04_1: exportar el Google Sheets vinculado al formulario como CSV."""
import argparse
import csv
import io
from pathlib import Path
from check_dependencies import asegurar
SHEET_ID = "13k_wY1b8MiIIC0bMz8VGKAokrbbImtXmp7UYrDhnrHM"

def main():
    parser = argparse.ArgumentParser(description="TA04_1: descargar el CSV de Google Sheets")
    parser.add_argument("--sheet-id", default=SHEET_ID)
    parser.add_argument("--gid", help="Identificador de la pestaña")
    parser.add_argument("-o", "--output", type=Path, default=Path(__file__).resolve().parents[1] / "data/TA04_1_incidencies.csv")
    args = parser.parse_args()
    asegurar("requests")
    import requests
    try:
        params = {"format": "csv"}
        if args.gid: params["gid"] = args.gid
        response = requests.get(f"https://docs.google.com/spreadsheets/d/{args.sheet_id}/export", params=params, timeout=30)
        response.raise_for_status()
        if "text/html" in response.headers.get("Content-Type", "").lower():
            raise ValueError("Google devolvió HTML; exporta desde Sheets con tu sesión autorizada.")
        cabecera = next(csv.reader(io.StringIO(response.content.decode("utf-8-sig"))), [])
        if len(cabecera) < 10:
            raise ValueError("CSV no válido: se esperan al menos 10 columnas")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_bytes(response.content)
        print(f"CSV guardado: {args.output}")
    except (requests.RequestException, OSError, ValueError) as err:
        parser.exit(1, f"Error: {err}\n")

if __name__ == "__main__":
    main()
