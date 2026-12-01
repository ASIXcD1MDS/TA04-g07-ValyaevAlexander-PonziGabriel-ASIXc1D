#!/usr/bin/env python3
"""TA04_4: lectura y saneamiento del XML, exportación JSON y control de ID.
También ofrece funciones reutilizables para el panel del ejercicio 3.
Puede ejecutarse sin otros scripts Python, usando la biblioteca estándar.
"""
import argparse
import base64
import html
import json
import os
import re
import sys
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from pathlib import Path

# Parámetros de validación
ANIO_MINIMO = 2020
HOY = datetime.now()
MAX_USUARIOS_AFECTADOS = 500

VALORES_BASURA = {
    "test", "prova", "prueba", "asdf", "qwerty",
    "xxx", "none", "null", "nan", "n/a", "na", "ni", "s/n"
}

# Mapa de homóglifos cirílicos y griegos que imitan letras latinas
HOMOGLIFOS = str.maketrans({
    "А": "A", "а": "a", "В": "B", "Е": "E", "е": "e", "Ё": "E", "ё": "e",
    "З": "3", "І": "I", "і": "i", "Ї": "I", "ї": "i", "К": "K", "к": "k",
    "М": "M", "м": "m", "Н": "H", "О": "O", "о": "o", "Р": "P", "р": "p",
    "С": "C", "с": "c", "Т": "T", "т": "t", "У": "Y", "у": "y", "Х": "X",
    "х": "x", "Ѕ": "S", "ѕ": "s", "Ј": "J", "ј": "j",
    "Α": "A", "α": "a", "Β": "B", "Ε": "E", "ε": "e", "Ζ": "Z", "Η": "H",
    "Ι": "I", "ι": "i", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "ο": "o",
    "Ρ": "P", "Τ": "T", "Υ": "Y", "Χ": "X"
})

ESCAPES_RESIDUALES = {
    "xf3": "ó", "xe0": "à", "xe8": "è", "xe9": "é", "xed": "í",
    "xf2": "ò", "xfa": "ú", "xe7": "ç", "xf1": "ñ", "xe1": "á"
}

MAPA_DEP = {
    "administració": "Administració", "administracio": "Administració",
    "administración": "Administració", "administracion": "Administració",
    "docència": "Docència", "docencia": "Docència",
    "direcció": "Direcció", "direccio": "Direcció",
    "dirección": "Direcció", "direccion": "Direcció",
    "biblioteca": "Biblioteca",
    "secretaria": "Secretaria", "secretaría": "Secretaria",
    "manteniment": "Manteniment", "mantenimiento": "Manteniment",
    "it": "IT",
    "orientació": "Orientació", "orientacio": "Orientació",
    "orientación": "Orientació", "orientacion": "Orientació",
    "comunicació": "Comunicació", "comunicacio": "Comunicació",
    "comunicación": "Comunicació", "comunicacion": "Comunicació",
    "cuina": "Cuina", "cocina": "Cuina",
    "consergeria": "Consergeria", "conserjería": "Consergeria", "conserjeria": "Consergeria",
    "altres": "Altres", "otros": "Altres"
}

MAPA_EQUIP = {
    "ordinador": "Ordinador", "ordenador": "Ordinador", "pc": "Ordinador",
    "impressora": "Impressora", "impresora": "Impressora",
    "monitor": "Monitor",
    "projector": "Projector", "proyector": "Projector",
    "webcam": "Webcam",
    "altaveus": "Altaveus", "altavoces": "Altaveus",
    "tauleta": "Tauleta", "tablet": "Tauleta",
    "escàner": "Escàner", "escaner": "Escàner", "escáner": "Escàner",
    "pissarra digital": "Pissarra digital", "pizarra digital": "Pissarra digital",
    "altres": "Altres", "otros": "Altres"
}

MAPA_CAT = {
    "hardware": "Hardware",
    "software": "Software",
    "xarxa": "Xarxa", "red": "Xarxa",
    "perifèrics": "Perifèrics", "periferics": "Perifèrics",
    "periféricos": "Perifèrics", "perifericos": "Perifèrics",
    "no identificat": "No identificat", "no identificado": "No identificat",
    "configuració": "Configuració", "configuracio": "Configuració",
    "configuración": "Configuració", "configuracion": "Configuració",
    "llicències": "Llicències", "llicencies": "Llicències",
    "licencias": "Llicències",
    "alimentació elèctrica": "Alimentació elèctrica",
    "alimentacio electrica": "Alimentació elèctrica",
    "alimentación eléctrica": "Alimentació elèctrica",
    "cablejat": "Cablejat", "cableado": "Cablejat",
    "altres": "Altres", "otros": "Altres"
}



def arreglar_mojibake(texto):
    """Repara UTF-8 mal interpretado como Latin-1/Windows-1252 (ej. AlimentaciÃ³)."""
    for enc in ("latin-1", "cp1252"):
        try:
            candidato = texto.encode(enc).decode("utf-8")
            if candidato != texto:
                return candidato
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return texto


def limpiar_unicode_raro(texto):
    """Normaliza fuentes matemáticas (NFKC) y elimina Zalgo, invisibles y emojis."""
    texto = unicodedata.normalize("NFKC", texto)
    return "".join(
        ch for ch in texto
        if unicodedata.category(ch) not in ("Mn", "Mc", "Me", "Cf", "Cc", "So")
    )


def arreglar_homoglifos_mixtos(texto):
    """Unifica homóglifos cirílicos/griegos en palabras con letras latinas."""
    palabras = []
    for tok in texto.split(" "):
        tiene_latin = any("LATIN" in unicodedata.name(c, "") for c in tok if c.isalpha())
        palabras.append(tok.translate(HOMOGLIFOS) if tiene_latin else tok)
    return " ".join(palabras)


def limpiar_texto(valor, decodificar=True):
    """Decodifica texto ofuscado y elimina caracteres de ruido."""
    if not valor:
        return "", False
    original = valor.strip()
    texto = original

    if decodificar:
        # 1. Entidades HTML (ej: &#73;&#78;&#86;...)
        if "&#" in texto or "&amp;" in texto:
            texto = html.unescape(html.unescape(texto))

        # 2. Escapes Unicode \uXXXX y hexadecimales \xXX
        if "\\u" in texto:
            texto = re.sub(
                r'\\u([0-9a-fA-F]{4})',
                lambda m: chr(int(m.group(1), 16)),
                texto
            )
        if "\\x" in texto:
            try:
                if re.search(r'(?:\\x[0-9a-fA-F]{2}){2,}', texto):
                    texto = re.sub(
                        r'(?:\\x[0-9a-fA-F]{2})+',
                        lambda m: bytes.fromhex(m.group(0).replace("\\x", "")).decode(
                            "utf-8", errors="replace"
                        ),
                        texto
                    )
                else:
                    texto = re.sub(
                        r'\\x([0-9a-fA-F]{2})',
                        lambda m: chr(int(m.group(1), 16)),
                        texto
                    )
            except Exception:
                pass

        # 3. Binario de 8 bits separado por espacios
        if re.fullmatch(r'(?:[01]{8}\s*){3,}', texto):
            try:
                text_bits = texto.replace(" ", "")
                dec = bytes(
                    int(text_bits[i:i + 8], 2) for i in range(0, len(text_bits), 8)
                ).decode("utf-8", errors="ignore")
                if dec and any(c.isalnum() for c in dec):
                    texto = dec
            except Exception:
                pass
        # 4. Hexadecimal separado por espacios (ej: 41 75 6c 61)
        elif re.fullmatch(r'(?:[0-9a-fA-F]{2}\s+){2,}[0-9a-fA-F]{2}', texto):
            try:
                dec = bytes.fromhex(texto.replace(" ", "")).decode("utf-8", errors="ignore")
                if dec and any(c.isalnum() for c in dec):
                    texto = dec
            except Exception:
                pass
        # 5. Octal separado por espacios (ej: 103 141 142 154 145 152 141 164 -> Cablejat)
        elif re.fullmatch(r'(?:[0-3][0-7]{2}\s+){2,}[0-3][0-7]{2}', texto):
            try:
                vals = [int(tok, 8) for tok in texto.split()]
                if all(0 <= v <= 255 for v in vals):
                    dec = bytes(vals).decode("utf-8", errors="ignore")
                    if dec and any(c.isalnum() for c in dec):
                        texto = dec
            except Exception:
                pass
        # 6. Base64 (ej: U2FsYSAwLjEx -> Sala 0.11)
        elif (
            len(texto) % 4 == 0
            and re.fullmatch(r'[A-Za-z0-9+/]{8,}={0,2}', texto)
            and " " not in texto
            and not texto.upper().startswith(("INV", "EQ"))
        ):
            try:
                dec = base64.b64decode(texto, validate=True).decode("utf-8")
                if dec and dec.isprintable() and any(c.isalpha() for c in dec):
                    texto = dec
            except Exception:
                pass

        # 7. Reparación de Mojibake, Unicode raro y homóglifos
        texto = arreglar_mojibake(texto)
        texto = limpiar_unicode_raro(texto)
        texto = arreglar_homoglifos_mixtos(texto)
        texto = re.sub(
            r'\b([A-Za-zÀ-ÿ]+)\s+(x(?:f3|e0|e8|e9|ed|f2|fa|e7|f1|e1))(?=\s|$)',
            lambda m: m.group(1) + ESCAPES_RESIDUALES[m.group(2).lower()],
            texto
        )

    # 8. Limpieza final de puntuación sobrante
    texto = re.sub(r'["«»]+', '', texto)
    texto = re.sub(r'[;\\<>]+', ' ', texto)
    texto = re.sub(r'!{2,}', '', texto)
    texto = re.sub(r'\s+', ' ', texto).strip(" ,.-")
    return texto, (texto != original)


def es_basura(texto):
    """Detecta campos vacíos, solo con símbolos/emojis o valores de prueba."""
    if not texto or not any(c.isalnum() for c in texto):
        return True
    return texto.lower() in VALORES_BASURA


def parsear_fecha(texto_fecha):
    """Convierte texto a datetime aceptando formatos comunes."""
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%y", "%Y/%m/%d"):
        try:
            return datetime.strptime(texto_fecha.strip(), fmt)
        except ValueError:
            continue
    return None


def normalizar_categoria(texto, mapa):
    """Mapea valores equivalentes al nombre canónico oficial."""
    return mapa.get(texto.strip().lower(), texto.strip().capitalize())


def normalizar_ubicacio(texto):
    """Unifica capitalización de aulas/salas (ej. 'lAbOrAtOrI 1.11' -> 'Laboratori 1.11')."""
    return " ".join(
        p.capitalize() if any(c.isalpha() for c in p) else p
        for p in texto.strip().split()
    )


def normalizar_inventari(texto):
    """Estandariza códigos de inventario (ej. 'INV 86813' -> 'INV-86813')."""
    return re.sub(r'^(INV|EQ)\s+(\d+)$', r'\1-\2', texto.upper().strip())


def validar_tecnico(texto):
    """Evita que ensayos largos, Morse o cadenas binarias ensucien la salida."""
    if not texto:
        return "Sin asignar", False
    if re.fullmatch(r'[.\-/\s]{8,}', texto):
        return "Contacto inválido / corrupto", True
    if re.fullmatch(r'[01\s]{16,}', texto):
        return "Contacto inválido / corrupto", True
    if re.fullmatch(r'(?:[0-9a-fA-F]{2}\s+){6,}[0-9a-fA-F]{2}', texto):
        return "Contacto inválido / corrupto", True
    if len(texto) > 55 or len(texto.split()) > 6:
        return "Contacto inválido / corrupto", True
    if not any(c.isalnum() for c in texto) or texto.lower() in VALORES_BASURA:
        return "Contacto inválido / corrupto", True
    return texto, False


def es_inventario_valido_reincidencia(inv):
    """Descarta códigos falsos cortos como 'N1' del ranking de reincidentes."""
    return len(inv) >= 4 and sum(c.isdigit() for c in inv) >= 2


def obtener_campo(elem, candidatos):
    """Obtiene texto del primer nodo XML coincidente."""
    for tag in candidatos:
        nodo = elem.find(tag)
        if nodo is not None and nodo.text is not None:
            return nodo.text
    for hijo in elem:
        for cand in candidatos:
            if cand in hijo.tag.lower() and hijo.text is not None:
                return hijo.text
    return ""


def procesar_xml(ruta_xml):
    """Procesa el XML en streaming aplicando saneamiento, filtrado y deduplicación."""
    total_leidos = 0
    saneados = 0
    tecnicos_corruptos = 0
    validos = []
    motivos_descarte = Counter()
    ejemplos_descarte = []
    vistos = set()
    ids_vistos = set()

    for _, elem in ET.iterparse(ruta_xml, events=("end",)):
        if elem.tag == "incidencia":
            total_leidos += 1
            id_reg = (elem.attrib.get("id") or str(total_leidos)).strip() or str(total_leidos)

            data_raw, _ = limpiar_texto(
                obtener_campo(elem, ["data_de_la_incidencia", "data"]),
                decodificar=False
            )
            usuario, s_usr = limpiar_texto(obtener_campo(elem, ["usuari_afectat", "usuari"]))
            dep, s_dep = limpiar_texto(obtener_campo(elem, ["departament"]))
            equip, s_eq = limpiar_texto(obtener_campo(elem, ["tipus_dequip", "tipus_equip", "equip"]))
            ubicacion, s_ub = limpiar_texto(obtener_campo(elem, ["ubicacio"]))
            inventario, s_inv = limpiar_texto(
                obtener_campo(elem, ["numero_dinventari", "num_inventari", "inventari"])
            )
            categoria, s_cat = limpiar_texto(
                obtener_campo(elem, ["categoria_de_lavaria", "categoria_avaria", "categoria"])
            )
            descripcion, s_desc = limpiar_texto(
                obtener_campo(elem, ["descripcio_de_la_incidencia", "descripcio"])
            )
            afectados_raw, _ = limpiar_texto(
                obtener_campo(elem, ["usuaris_afectats", "afectats"]),
                decodificar=False
            )
            tec_raw, s_tec = limpiar_texto(
                obtener_campo(elem, ["contacte_del_tecnic_assignat", "contacte_tecnic", "tecnic"])
            )

            dt = parsear_fecha(data_raw)
            motiu = None
            num_afectados = 0

            if dt is None:
                motiu = "Fecha inválida o vacía"
            elif dt.year > HOY.year:
                motiu = f"Fecha futura anómala (año {dt.year})"
            elif dt > HOY:
                motiu = "Fecha futura (posterior a hoy)"
            elif dt.year < ANIO_MINIMO:
                motiu = f"Fecha demasiado antigua (< {ANIO_MINIMO})"
            else:
                try:
                    num_afectados = int(afectados_raw)
                    if not (1 <= num_afectados <= MAX_USUARIOS_AFECTADOS):
                        raise ValueError
                except ValueError:
                    motiu = "Usuarios afectados no numérico o fuera de rango"

            if not motiu and any(
                es_basura(c) for c in (dep, equip, ubicacion, inventario, categoria, descripcion)
            ):
                motiu = "Campos obligatorios vacíos o con ruido/emojis"

            if not motiu and id_reg in ids_vistos:
                motiu = "ID duplicado"

            if not motiu:
                dep_n = normalizar_categoria(dep, MAPA_DEP)
                equip_n = normalizar_categoria(equip, MAPA_EQUIP)
                cat_n = normalizar_categoria(categoria, MAPA_CAT)
                ubic_n = normalizar_ubicacio(ubicacion)
                inv_n = normalizar_inventari(inventario)
                tec_n, es_tec_corrupto = validar_tecnico(tec_raw)

                clave = (dt.strftime("%Y-%m-%d"), inv_n, cat_n, descripcion.lower())
                if clave in vistos:
                    motiu = "Registro duplicado"
                else:
                    vistos.add(clave)

            if motiu:
                motivos_descarte[motiu] += 1
                if len(ejemplos_descarte) < 5:
                    ejemplos_descarte.append((id_reg, motiu, data_raw or "-"))
            else:
                if any((s_usr, s_dep, s_eq, s_ub, s_inv, s_cat, s_desc, s_tec)):
                    saneados += 1
                if es_tec_corrupto:
                    tecnicos_corruptos += 1

                ids_vistos.add(id_reg)
                validos.append({
                    "id": id_reg,
                    "fecha": dt,
                    "marca_temporal": obtener_campo(elem, ["marca_temporal"]),
                    "usuario": usuario or "Anónimo",
                    "departamento": dep_n,
                    "tipo_equipo": equip_n,
                    "ubicacion": ubic_n,
                    "inventario": inv_n,
                    "categoria": cat_n,
                    "descripcion": descripcion,
                    "usuarios_afectados": num_afectados,
                    "tecnico": tec_n
                })

            elem.clear()

    return {
        "total_leidos": total_leidos,
        "saneados": saneados,
        "tecnicos_corruptos": tecnicos_corruptos,
        "validos": validos,
        "motivos_descarte": motivos_descarte,
        "ejemplos_descarte": ejemplos_descarte
    }



def localizar_xml(argumento=None):
    """
    Localiza incidencies.xml usando la ubicación de este script, no el
    directorio actual de la terminal.

    Prioridad:
    1. Ruta indicada como argumento.
    2. data/TA04_2_incidencies.xml en la raíz del proyecto (carpeta padre de src/).
    3. incidencies.xml en la raíz del proyecto o junto al script.
    """
    carpeta_script = Path(__file__).resolve().parent
    raiz_proyecto = carpeta_script.parent if carpeta_script.name == "src" else carpeta_script
    carpeta_data = raiz_proyecto / "data"

    if argumento:
        ruta_argumento = Path(argumento).expanduser()
        if ruta_argumento.is_file():
            return ruta_argumento.resolve()
        desde_proyecto = raiz_proyecto / ruta_argumento
        if desde_proyecto.is_file():
            return desde_proyecto.resolve()
        nombre = ruta_argumento.name
        for candidato in (carpeta_data / nombre, raiz_proyecto / nombre, carpeta_script / nombre):
            if candidato.is_file():
                return candidato.resolve()
        raise FileNotFoundError(f"No se encuentra la ruta indicada: {argumento}")

    nombres = ("TA04_2_incidencies.xml", "incidencies.xml", "Incidencies.xml", "incidencias.xml", "Incidencias.xml")
    candidatos = [carpeta_data / n for n in nombres]
    candidatos += [raiz_proyecto / n for n in nombres]
    candidatos += [carpeta_script / n for n in nombres]

    for candidato in candidatos:
        if candidato.is_file():
            return candidato.resolve()

    rutas_probadas = "\n".join(f"  - {ruta}" for ruta in candidatos[:4])
    raise FileNotFoundError(
        "No se ha encontrado el archivo XML. Rutas comprobadas:\n"
        f"{rutas_probadas}\n"
        "Comprueba que data/TA04_2_incidencies.xml existe o ejecuta primero TA04_2_csv_to_xml.py."
    )


CARPETA_SCRIPT = Path(__file__).resolve().parent
RUTA_JSON = (CARPETA_SCRIPT.parent / "data" if CARPETA_SCRIPT.name == "src" else CARPETA_SCRIPT) / "TA04_4_incidencies.json"

def exportar_json(registros, ruta=RUTA_JSON, modo=None):
    ruta = Path(ruta)
    if ruta.exists() and modo is None:
        while True:
            try:
                opcion = input("El JSON ya existe. [S] Sobrescribir / [A] Añadir / [C] Cancelar: ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                opcion = "c"
            if opcion in ("c", "cancelar"):
                print("Exportación cancelada; no se ha modificado el archivo.")
                return None
            if opcion in ("s", "sobrescribir", "1", "a", "añadir", "2"):
                modo = "overwrite" if opcion in ("s", "sobrescribir", "1") else "append"
                break
            print("Opción no válida.")
    if modo not in (None, "overwrite", "append"):
        raise ValueError("Modo de exportación desconocido")
    anteriores = []
    if ruta.exists() and modo == "append":
        with ruta.open(encoding="utf-8-sig") as f:
            anteriores = json.load(f)
        if not isinstance(anteriores, list) or any(not isinstance(r, dict) or not str(r.get("id", "")).strip() or r.get("id") is None for r in anteriores):
            raise ValueError("El JSON existente debe ser una lista de incidencias con ID; no se ha modificado.")
    resultado = list(anteriores)
    vistos = {str(r["id"]).strip() for r in anteriores}
    if len(vistos) != len(anteriores):
        raise ValueError("El JSON anterior ya contiene ID duplicados; conserva una copia y revisa el archivo antes de añadir.")
    nuevos = 0
    for registro in registros:
        item = dict(registro)
        identificador = str(item.get("id", "")).strip()
        if not identificador or item.get("id") is None:
            raise ValueError("Incidencia sin ID")
        if identificador in vistos:
            continue
        item["id"] = identificador
        if isinstance(item.get("fecha"), datetime):
            item["fecha"] = item["fecha"].strftime("%Y-%m-%d")
        resultado.append(item)
        vistos.add(identificador)
        nuevos += 1
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=ruta.parent, delete=False) as f:
            tmp = Path(f.name)
            json.dump(resultado, f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, ruta)
    finally:
        if tmp is not None and tmp.exists():
            tmp.unlink()
    print(f"JSON guardado: {ruta} | nuevas: {nuevos} | total: {len(resultado)}")
    return ruta

def main():
    parser = argparse.ArgumentParser(description="TA04_4: crear o actualizar TA04_4_incidencies.json")
    parser.add_argument("xml", nargs="?", help="Ruta del XML")
    parser.add_argument("-f", "--fitxer", help="Ruta del XML")
    parser.add_argument("-o", "--json", default=RUTA_JSON, help="Ruta de salida JSON")
    parser.add_argument("--json-mode", choices=["overwrite", "append"], help="Modo explícito opcional; sin él se pregunta si existe")
    args = parser.parse_args()
    try:
        from TA04_3_procesar_xml import llegir_xml, processar, registro_para_web
        registros = [registro_para_web(r) for r in processar(llegir_xml(localizar_xml(args.fitxer or args.xml)))]
        print(f"Leídas: {len(registros)} | válidas: {sum(r['valida'] for r in registros)}")
        exportar_json(registros, args.json, args.json_mode)
        return 0
    except (OSError, ET.ParseError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
