#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CONVERSOR DE CSV A XML - INCIDÈNCIES TIC (ASIXcD TA04 - Part 2)

Fitxer: src/TA04_2_csv_to_xml.py
Descripció: Llegeix el fitxer 'data/TA04_1_incidencies.csv' i genera un document XML
            estructurat i formatat 'data/TA04_2_incidencies.xml'.
"""

import argparse
from pathlib import Path
import csv
import os
import re
import xml.etree.ElementTree as ET
from xml.dom import minidom


def netejar_nom_etiqueta(text):
    """
    Normalitza els títols de les columnes del CSV per convertir-los
    en etiquetes XML vàlides.
    """
    mapa_caracters = {
        'à': 'a', 'è': 'e', 'é': 'e', 'í': 'i', 'ò': 'o', 'ó': 'o', 'ú': 'u', 'ü': 'u',
        'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u', 'ç': 'c', 'ñ': 'n',
        ' ': '_', '.': '', '/': '_', '-': '_', '(': '', ')': '', '?': '', "'": ''
    }
    text_net = text.strip().lower()
    for origen, desti in mapa_caracters.items():
        text_net = text_net.replace(origen, desti)
    text_net = re.sub(r'[^a-z0-9_]', '', text_net)
    text_net = re.sub(r'_+', '_', text_net).strip('_')
    if not text_net or text_net[0].isdigit():
        text_net = f"camp_{text_net}"
    return {"marca_de_temps": "marca_temporal", "marca_de_tiempo": "marca_temporal", "timestamp": "marca_temporal"}.get(text_net, text_net)


def csv_a_xml(fitxer_csv, fitxer_xml):
    """Converteix les files del CSV en un document XML indentat."""
    if not os.path.exists(fitxer_csv):
        print(f"[-] Error: No s'ha trobat el fitxer '{fitxer_csv}'.")
        raise FileNotFoundError(fitxer_csv)

    os.makedirs(os.path.dirname(fitxer_xml) or ".", exist_ok=True)
    arrel = ET.Element("incidencies")

    with open(fitxer_csv, mode="r", encoding="utf-8-sig", newline="") as f:
        lector = csv.reader(f)
        capcaleres = next(lector, None)
        if not capcaleres:
            print(f"[-] Error: El fitxer '{fitxer_csv}' està buit.")
            raise ValueError("CSV buit")

        etiquetes = []
        for col in capcaleres:
            base = netejar_nom_etiqueta(col)
            etiqueta, n = base, 2
            while etiqueta in etiquetes:
                etiqueta = f"{base}_{n}"
                n += 1
            etiquetes.append(etiqueta)
        id_col = etiquetes.index("id") if "id" in etiquetes else None
        vistos = set()

        for idx, fila in enumerate(lector, start=1):
            if not any(celda.strip() for celda in fila):
                continue
            if len(fila) != len(etiquetes):
                raise ValueError(f"Fila {idx}: {len(fila)} camps; esperats {len(etiquetes)}")
            id_reg = fila[id_col].strip() if id_col is not None else str(idx)
            if not id_reg or id_reg in vistos:
                raise ValueError(f"Fila {idx}: ID buit o repetit")
            if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", id_reg):
                raise ValueError(f"Fila {idx}: ID no vàlid en XML")
            vistos.add(id_reg)
            incidencia = ET.SubElement(arrel, "incidencia", id=id_reg)
            for etiqueta, valor in zip(etiquetes, fila):
                node = ET.SubElement(incidencia, etiqueta)
                node.text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", valor.strip())

    xml_en_brut = ET.tostring(arrel, encoding="utf-8")
    xml_formatat = minidom.parseString(xml_en_brut).toprettyxml(
        indent="    ", encoding="utf-8"
    )

    with open(fitxer_xml, mode="wb") as f_out:
        f_out.write(xml_formatat)

    print(f"[+] Conversió finalitzada amb èxit. Fitxer '{fitxer_xml}' generat correctament.")


if __name__ == "__main__":
    script_dir = Path(__file__).resolve().parent
    root = script_dir.parent if script_dir.name == "src" else script_dir
    data_dir = root / "data" if script_dir.name == "src" or (root / "data").is_dir() else root
    candidates = [folder / name for folder in (data_dir, script_dir, Path.cwd())
                  for name in ("TA04_1_incidencies.csv", "incidencies.csv")]
    default_csv = next((p for p in candidates if p.is_file()), candidates[0])
    parser = argparse.ArgumentParser(description="TA04_2: convertir CSV a XML")
    parser.add_argument("csv", nargs="?", default=default_csv)
    parser.add_argument("xml", nargs="?", default=data_dir / "TA04_2_incidencies.xml")
    args = parser.parse_args()
    try:
        csv_a_xml(args.csv, args.xml)
    except (OSError, ValueError) as err:
        parser.exit(1, f"Error: {err}\n")
