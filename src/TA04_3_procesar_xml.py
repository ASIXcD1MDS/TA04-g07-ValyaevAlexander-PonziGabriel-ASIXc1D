#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
DASHBOARD INTERACTIVO DE INCIDENCIAS XML (ASIXc TA04 - Parte 3)
==============================================================================
Archivo : src/TA04_3_procesar_xml.py
Estructura esperada del proyecto:

    TA04-G07-.../
    ├── data/   TA04_2_incidencies.xml, TA04_1_incidencies.csv, TA04_4_incidencies.json
    ├── src/    TA04_3_procesar_xml.py (este archivo), TA04_4_incidencies.py, ...
    └── web/    index.html, TA04_3_2_plantilla.html

Uso:
    python src/TA04_3_procesar_xml.py                 -> busca data/TA04_2_incidencies.xml
    python src/TA04_3_procesar_xml.py ruta/al.xml     -> usa el XML indicado

Descripción: Lee el XML de incidencias en streaming (iterparse), sanea texto
             ofuscado (Mojibake, octal, Zalgo, homóglifos, Base64, hex, HTML),
             filtra registros erróneos y ofrece un menú interactivo con
             tablas y gráficos de barras en la terminal.
==============================================================================
"""

import argparse
import base64
import binascii
import codecs
import collections
import datetime as dt
import html
import json
import re
import tempfile
import warnings
import subprocess
import os
import statistics
import sys
import unicodedata
import webbrowser
from urllib.request import urlopen
from urllib.parse import urlparse
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from check_dependencies import faltantes, preparar
from TA04_4_incidencies import (procesar_xml, localizar_xml,
    es_inventario_valido_reincidencia, HOY)

# Activa los colores ANSI también en la consola de Windows (cmd / PowerShell)
if os.name == "nt":
    os.system("")

# Fuerza UTF-8 en la salida para que las cajas Unicode se vean bien
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ----------------------------------------------------------------------------
# CONSTANTES
# ----------------------------------------------------------------------------
CARPETA_SCRIPT = Path(__file__).resolve().parent
RAIZ_PROYECTO = CARPETA_SCRIPT.parent if CARPETA_SCRIPT.name == "src" else CARPETA_SCRIPT
CARPETA_WEB = RAIZ_PROYECTO / "web"
CARPETA_WEB_LOCAL = RAIZ_PROYECTO / "local-web"
# URL configurable; en un clon de GitHub se deriva de origin.
# El valor por defecto conserva la URL original al extraer el ZIP sin .git.
URL_WEB_PREDETERMINADA = "https://asixcd1mds.github.io/TA04-g07-ValyaevAlexander-PonziGabriel-ASIXc1D/"


def obtener_url_web():
    configurada = os.environ.get("TA04_URL_WEB", "").strip()
    if configurada:
        return configurada
    if (RAIZ_PROYECTO / ".git").exists():
        try:
            origen = subprocess.run(["git", "config", "--get", "remote.origin.url"],
                                    cwd=RAIZ_PROYECTO, capture_output=True, text=True,
                                    timeout=2, check=True).stdout.strip()
            if origen.startswith("git@github.com:"):
                origen = "https://github.com/" + origen.split(":", 1)[1]
            parsed = urlparse(origen)
            if parsed.hostname == "github.com":
                partes = parsed.path.strip("/").removesuffix(".git").split("/")
                if len(partes) == 2 and all(partes):
                    propietario, repo = partes
                    return f"https://{propietario.lower()}.github.io/{repo}/"
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    return URL_WEB_PREDETERMINADA

# Códigos de color ANSI
VERDE = "\033[92m"
ROJO = "\033[91m"
AMARILLO = "\033[93m"
AZUL = "\033[94m"
CIAN = "\033[96m"
MAGENTA = "\033[95m"
BLANCO = "\033[97m"
NEGRITA = "\033[1m"
GRIS = "\033[90m"
RESET = "\033[0m"

ANCHO_CAJA = 81  # Ancho uniforme de todas las tablas y tarjetas

# ----------------------------------------------------------------------------
# UTILIDADES DE PRESENTACIÓN
# ----------------------------------------------------------------------------
def ancho_visual(texto):
    """Calcula el ancho real en terminal teniendo en cuenta caracteres anchos."""
    w = 0
    for ch in str(texto):
        if unicodedata.combining(ch):
            continue
        w += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return w


def ajustar_col(texto, ancho, alinear="izq"):
    """Trunca de forma segura según ancho visual y rellena con espacios."""
    s = str(texto)
    if ancho_visual(s) > ancho:
        rec = ""
        w = 0
        limite = ancho if ancho <= 3 else ancho - 3
        for ch in s:
            cw = 0 if unicodedata.combining(ch) else (
                2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
            )
            if w + cw > limite:
                break
            rec += ch
            w += cw
        s = rec if ancho <= 3 else rec + "..."
    faltan = max(0, ancho - ancho_visual(s))
    return (s + " " * faltan) if alinear == "izq" else (" " * faltan + s)


def barra_coloreada(valor, maximo, ancho, color):
    """Construye una barra de progreso con ancho exacto sin romper bordes."""
    if maximo <= 0 or valor <= 0:
        return f"{GRIS}{'░' * ancho}{RESET}"
    llenos = max(1, round((valor / maximo) * ancho))
    llenos = min(llenos, ancho)
    return f"{color}{'█' * llenos}{GRIS}{'░' * (ancho - llenos)}{RESET}"


def titulo_seccion(num, texto):
    """Imprime un encabezado de sección limpio y uniforme."""
    print(f"\n  {NEGRITA}{CIAN}[{num}] {texto}{RESET}")


def limpiar_pantalla():
    os.system("cls" if os.name == "nt" else "clear")


def pausa():
    try:
        input(f"\n  {GRIS}Pulsa ENTER para volver al menú...{RESET}")
    except EOFError:
        pass


def banner(subtitulo=None):
    """Cabecera principal del panel (81 chars)."""
    borde_doble = "═" * (ANCHO_CAJA - 2)
    print(f"\n  {CIAN}╔{borde_doble}╗{RESET}")
    print(f"  {CIAN}║{RESET} {NEGRITA}{BLANCO}{ajustar_col('PANEL DE ANÁLISIS DE INCIDENCIAS TIC Y AUDIOVISUALES (ASIXc TA04)', ANCHO_CAJA - 4)}{RESET} {CIAN}║{RESET}")
    if subtitulo:
        print(f"  {CIAN}║{RESET} {GRIS}{ajustar_col(subtitulo, ANCHO_CAJA - 4)}{RESET} {CIAN}║{RESET}")
    print(f"  {CIAN}╚{borde_doble}╝{RESET}")


# ----------------------------------------------------------------------------
# CÁLCULO DE ESTADÍSTICAS DEL XML
# ----------------------------------------------------------------------------
def calcular_agregaciones(res):
    """Calcula una sola vez todos los contadores que usan las secciones."""
    validos = res["validos"]
    agg = {
        "afectados": [r["usuarios_afectados"] for r in validos],
        "cat_cnt": Counter(), "cat_imp": defaultdict(int),
        "eq_cnt": Counter(), "eq_imp": defaultdict(int),
        "dep_cnt": Counter(), "dep_imp": defaultdict(int),
        "ubic_cnt": Counter(), "ubic_imp": defaultdict(int),
        "mes_cnt": Counter(), "mes_imp": defaultdict(int),
        "tec_cnt": Counter(), "tec_imp": defaultdict(int),
        "inv_cnt": Counter(),
        "inv_eq": defaultdict(Counter), "inv_ub": defaultdict(Counter),
        "inv_afe": defaultdict(int),
        "sin_asignar": 0,
    }
    for r in validos:
        af = r["usuarios_afectados"]
        agg["cat_cnt"][r["categoria"]] += 1
        agg["cat_imp"][r["categoria"]] += af
        agg["eq_cnt"][r["tipo_equipo"]] += 1
        agg["eq_imp"][r["tipo_equipo"]] += af
        agg["dep_cnt"][r["departamento"]] += 1
        agg["dep_imp"][r["departamento"]] += af
        agg["ubic_cnt"][r["ubicacion"]] += 1
        agg["ubic_imp"][r["ubicacion"]] += af
        mes = r["fecha"].strftime("%Y-%m")
        agg["mes_cnt"][mes] += 1
        agg["mes_imp"][mes] += af

        if es_inventario_valido_reincidencia(r["inventario"]):
            inv = r["inventario"]
            agg["inv_cnt"][inv] += 1
            agg["inv_eq"][inv][r["tipo_equipo"]] += 1
            agg["inv_ub"][inv][r["ubicacion"]] += 1
            agg["inv_afe"][inv] += af

        if r["tecnico"] == "Sin asignar":
            agg["sin_asignar"] += 1
        elif r["tecnico"] != "Contacto inválido / corrupto":
            agg["tec_cnt"][r["tecnico"]] += 1
            agg["tec_imp"][r["tecnico"]] += af
    return agg


# ----------------------------------------------------------------------------
# SECCIONES DEL INFORME (cada una se puede mostrar por separado desde el menú)
# ----------------------------------------------------------------------------
def agrupar_items(contador, impacto, max_filas=9):
    """Agrupa las categorías minoritarias en 'Otros' si superan el máximo de filas."""
    ordenados = contador.most_common()
    if len(ordenados) <= max_filas:
        return [(k, v, impacto[k]) for k, v in ordenados]
    top = [(k, v, impacto[k]) for k, v in ordenados[:max_filas - 1]]
    resto_cnt = sum(v for _, v in ordenados[max_filas - 1:])
    resto_imp = sum(impacto[k] for k, _ in ordenados[max_filas - 1:])
    n_tipos = len(ordenados) - (max_filas - 1)
    top.append((f"Otros ({n_tipos} tipos)", resto_cnt, resto_imp))
    return top


def render_tabla_distribucion(titulo, num_sec, contador, impacto, total, color=CIAN, max_filas=9):
    """Renderiza una tabla de 6 columnas (81 chars) con distribución y media."""
    filas = agrupar_items(contador, impacto, max_filas=max_filas)
    max_val = max((v for _, v, _ in filas), default=1)
    W_NOM, W_NUM, W_PCT, W_BAR, W_AFE, W_MED = 22, 6, 6, 16, 7, 5

    b_top = f"┌{'─'*(W_NOM+2)}┬{'─'*(W_NUM+2)}┬{'─'*(W_PCT+2)}┬{'─'*(W_BAR+2)}┬{'─'*(W_AFE+2)}┬{'─'*(W_MED+2)}┐"
    b_mid = f"├{'─'*(W_NOM+2)}┼{'─'*(W_NUM+2)}┼{'─'*(W_PCT+2)}┼{'─'*(W_BAR+2)}┼{'─'*(W_AFE+2)}┼{'─'*(W_MED+2)}┤"
    b_bot = f"└{'─'*(W_NOM+2)}┴{'─'*(W_NUM+2)}┴{'─'*(W_PCT+2)}┴{'─'*(W_BAR+2)}┴{'─'*(W_AFE+2)}┴{'─'*(W_MED+2)}┘"

    titulo_seccion(num_sec, titulo)
    print(f"  {GRIS}{b_top}{RESET}")
    print(
        f"  {GRIS}│{RESET} {NEGRITA}{ajustar_col('Categoría / Elemento', W_NOM)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Incid.', W_NUM, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('%', W_PCT, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Distribución', W_BAR)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Afect.', W_AFE, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Media', W_MED, 'der')}{RESET} {GRIS}│{RESET}"
    )
    print(f"  {GRIS}{b_mid}{RESET}")

    for nom, cnt, afe in filas:
        pct = (cnt / total * 100) if total else 0
        med = (afe / cnt) if cnt else 0
        bar = barra_coloreada(cnt, max_val, W_BAR, color)
        print(
            f"  {GRIS}│{RESET} {ajustar_col(nom, W_NOM)} "
            f"{GRIS}│{RESET} {ajustar_col(cnt, W_NUM, 'der')} "
            f"{GRIS}│{RESET} {ajustar_col(f'{pct:.1f}%', W_PCT, 'der')} "
            f"{GRIS}│{RESET} {bar} "
            f"{GRIS}│{RESET} {ajustar_col(afe, W_AFE, 'der')} "
            f"{GRIS}│{RESET} {ajustar_col(f'{med:.1f}', W_MED, 'der')} {GRIS}│{RESET}"
        )

    print(f"  {GRIS}{b_bot}{RESET}")


def sec_auditoria(res, agg=None):
    total_leidos = res["total_leidos"]
    validos = res["validos"]
    descarte = res["motivos_descarte"]
    ejemplos = res["ejemplos_descarte"]
    t_validos = len(validos)
    t_descarte = sum(descarte.values())
    pct_val = (t_validos / total_leidos * 100) if total_leidos else 0
    pct_san = (res["saneados"] / t_validos * 100) if t_validos else 0

    titulo_seccion(1, "AUDITORÍA DE CALIDAD Y LIMPIEZA DE DATOS")
    print(f"  {GRIS}┌{'─'*39}┬{'─'*39}┐{RESET}")
    print(
        f"  {GRIS}│{RESET} {NEGRITA}{ajustar_col('Resumen de Ingesta XML', 37)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Desglose de Descartes', 37)}{RESET} {GRIS}│{RESET}"
    )
    print(f"  {GRIS}├{'─'*39}┼{'─'*39}┤{RESET}")

    col_izq = [
        ("Registros leídos", f"{total_leidos}", BLANCO),
        ("Válidos para análisis", f"{t_validos} ({pct_val:.1f}%)", VERDE),
        ("Saneados/decodificados", f"{res['saneados']} ({pct_san:.1f}%)", CIAN),
        ("Descartados (inválidos)", f"{t_descarte}", ROJO),
        ("Téc. corruptos aislados", f"{res['tecnicos_corruptos']}", AMARILLO),
    ]
    col_der = [(m, f"{q}", ROJO) for m, q in descarte.most_common(5)]
    if not col_der:
        col_der = [("Sin registros descartados", "0", VERDE)]

    for i in range(max(len(col_izq), len(col_der))):
        if i < len(col_izq):
            lbl, val, col = col_izq[i]
            txt_i = f"{ajustar_col(lbl + ':', 25)} {col}{ajustar_col(val, 11, 'der')}{RESET}"
        else:
            txt_i = " " * 37
        if i < len(col_der):
            lbl_d, val_d, col_d = col_der[i]
            txt_d = f"{ajustar_col(lbl_d, 30)} {col_d}{ajustar_col(val_d, 6, 'der')}{RESET}"
        else:
            txt_d = " " * 37
        print(f"  {GRIS}│{RESET} {txt_i} {GRIS}│{RESET} {txt_d} {GRIS}│{RESET}")
    print(f"  {GRIS}└{'─'*39}┴{'─'*39}┘{RESET}")

    if ejemplos:
        print(f"  {GRIS}  Muestra descartada: " + " | ".join(
            f"#{id_r} ({d}: {m})" for id_r, m, d in ejemplos[:3]
        ) + RESET)


def sec_kpis(res, agg):
    validos = res["validos"]
    t_validos = len(validos)
    afectados = agg["afectados"]
    top_cat, top_cat_n = agg["cat_cnt"].most_common(1)[0]
    top_eq, top_eq_n = agg["eq_cnt"].most_common(1)[0]
    top_dep, top_dep_n = agg["dep_cnt"].most_common(1)[0]

    titulo_seccion(2, "RESUMEN EJECUTIVO DE IMPACTO (KPIs)")
    print(f"  {GRIS}┌{'─'*39}┬{'─'*39}┐{RESET}")
    kpis_izq = [
        ("Usuarios afectados", f"{sum(afectados)} pers."),
        ("Media por incidencia", f"{statistics.mean(afectados):.2f} pers."),
        ("Mediana | Rango", f"{statistics.median(afectados):.1f} | [{min(afectados)}..{max(afectados)}]")
    ]
    kpis_der = [
        ("Avería principal", f"{top_cat} ({top_cat_n/t_validos*100:.1f}%)"),
        ("Equipo crítico", f"{top_eq} ({top_eq_n/t_validos*100:.1f}%)"),
        ("Depto. afectado", f"{top_dep} ({top_dep_n/t_validos*100:.1f}%)")
    ]
    for (li, vi), (ld, vd) in zip(kpis_izq, kpis_der):
        t_i = f"{ajustar_col(li + ':', 24)} {VERDE}{ajustar_col(vi, 12, 'der')}{RESET}"
        t_d = f"{ajustar_col(ld + ':', 17)} {CIAN}{ajustar_col(vd, 19, 'der')}{RESET}"
        print(f"  {GRIS}│{RESET} {t_i} {GRIS}│{RESET} {t_d} {GRIS}│{RESET}")
    print(f"  {GRIS}└{'─'*39}┴{'─'*39}┘{RESET}")


def sec_categorias(res, agg):
    render_tabla_distribucion("DISTRIBUCIÓN POR CATEGORÍA DE AVERÍA", 3,
                              agg["cat_cnt"], agg["cat_imp"], len(res["validos"]), color=VERDE)


def sec_equipos(res, agg):
    render_tabla_distribucion("DISTRIBUCIÓN POR TIPO DE EQUIPO", 4,
                              agg["eq_cnt"], agg["eq_imp"], len(res["validos"]), color=CIAN)


def sec_departamentos(res, agg):
    render_tabla_distribucion("INCIDENCIAS POR DEPARTAMENTO", 5,
                              agg["dep_cnt"], agg["dep_imp"], len(res["validos"]), color=MAGENTA)


def sec_ubicaciones(res, agg):
    t_validos = len(res["validos"])
    W_RK, W_UB, W_NU, W_PC, W_BR, W_AF = 2, 25, 7, 7, 14, 7
    titulo_seccion(6, "TOP 5 UBICACIONES CON MÁS INCIDENCIAS")
    print(f"  {GRIS}┌{'─'*(W_RK+2)}┬{'─'*(W_UB+2)}┬{'─'*(W_NU+2)}┬{'─'*(W_PC+2)}┬{'─'*(W_BR+2)}┬{'─'*(W_AF+2)}┐{RESET}")
    print(
        f"  {GRIS}│{RESET} {NEGRITA}{ajustar_col('#', W_RK, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Ubicación', W_UB)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Incid.', W_NU, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('%', W_PC, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Gráfico', W_BR)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Afect.', W_AF, 'der')}{RESET} {GRIS}│{RESET}"
    )
    print(f"  {GRIS}├{'─'*(W_RK+2)}┼{'─'*(W_UB+2)}┼{'─'*(W_NU+2)}┼{'─'*(W_PC+2)}┼{'─'*(W_BR+2)}┼{'─'*(W_AF+2)}┤{RESET}")
    top_ub = agg["ubic_cnt"].most_common(5)
    max_ub = top_ub[0][1] if top_ub else 1
    for idx, (ub, cnt) in enumerate(top_ub, start=1):
        pct = cnt / t_validos * 100
        bar = barra_coloreada(cnt, max_ub, W_BR, AMARILLO)
        print(
            f"  {GRIS}│{RESET} {ajustar_col(idx, W_RK, 'der')} "
            f"{GRIS}│{RESET} {ajustar_col(ub, W_UB)} "
            f"{GRIS}│{RESET} {ajustar_col(cnt, W_NU, 'der')} "
            f"{GRIS}│{RESET} {ajustar_col(f'{pct:.1f}%', W_PC, 'der')} "
            f"{GRIS}│{RESET} {bar} "
            f"{GRIS}│{RESET} {ajustar_col(agg['ubic_imp'][ub], W_AF, 'der')} {GRIS}│{RESET}"
        )
    print(f"  {GRIS}└{'─'*(W_RK+2)}┴{'─'*(W_UB+2)}┴{'─'*(W_NU+2)}┴{'─'*(W_PC+2)}┴{'─'*(W_BR+2)}┴{'─'*(W_AF+2)}┘{RESET}")


def sec_reincidentes(res, agg):
    reincidentes = [(cod, q) for cod, q in agg["inv_cnt"].most_common(5) if q > 1]
    titulo_seccion(7, "EQUIPOS REINCIDENTES (INVENTARIOS CON > 1 INCIDENCIA)")
    W_COD, W_TEQ, W_UBH, W_INC, W_AFP = 14, 17, 22, 6, 6
    print(f"  {GRIS}┌{'─'*(W_COD+2)}┬{'─'*(W_TEQ+2)}┬{'─'*(W_UBH+2)}┬{'─'*(W_INC+2)}┬{'─'*(W_AFP+2)}┐{RESET}")
    print(
        f"  {GRIS}│{RESET} {NEGRITA}{ajustar_col('Código Inv.', W_COD)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Tipo de Equipo', W_TEQ)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Ubicación Principal', W_UBH)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Incid.', W_INC, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Afect.', W_AFP, 'der')}{RESET} {GRIS}│{RESET}"
    )
    print(f"  {GRIS}├{'─'*(W_COD+2)}┼{'─'*(W_TEQ+2)}┼{'─'*(W_UBH+2)}┼{'─'*(W_INC+2)}┼{'─'*(W_AFP+2)}┤{RESET}")
    if reincidentes:
        for cod, q in reincidentes:
            eq_p = agg["inv_eq"][cod].most_common(1)[0][0]
            ub_p = agg["inv_ub"][cod].most_common(1)[0][0]
            print(
                f"  {GRIS}│{RESET} {ROJO}{ajustar_col(cod, W_COD)}{RESET} "
                f"{GRIS}│{RESET} {ajustar_col(eq_p, W_TEQ)} "
                f"{GRIS}│{RESET} {ajustar_col(ub_p, W_UBH)} "
                f"{GRIS}│{RESET} {ROJO}{ajustar_col(q, W_INC, 'der')}{RESET} "
                f"{GRIS}│{RESET} {ajustar_col(agg['inv_afe'][cod], W_AFP, 'der')} {GRIS}│{RESET}"
            )
    else:
        print(f"  {GRIS}│{RESET} {GRIS}{ajustar_col('No se han detectado códigos de inventario reincidentes.', ANCHO_CAJA - 4)}{RESET} {GRIS}│{RESET}")
    print(f"  {GRIS}└{'─'*(W_COD+2)}┴{'─'*(W_TEQ+2)}┴{'─'*(W_UBH+2)}┴{'─'*(W_INC+2)}┴{'─'*(W_AFP+2)}┘{RESET}")


def sec_mensual(res, agg):
    t_validos = len(res["validos"])
    mes_cnt, mes_imp = agg["mes_cnt"], agg["mes_imp"]
    W_MS, W_MI, W_MP, W_MB, W_MA = 10, 7, 7, 33, 8
    titulo_seccion(8, "EVOLUCIÓN MENSUAL DE INCIDENCIAS")
    print(f"  {GRIS}┌{'─'*(W_MS+2)}┬{'─'*(W_MI+2)}┬{'─'*(W_MP+2)}┬{'─'*(W_MB+2)}┬{'─'*(W_MA+2)}┐{RESET}")
    print(
        f"  {GRIS}│{RESET} {NEGRITA}{ajustar_col('Mes', W_MS)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Incid.', W_MI, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('%', W_MP, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Tendencia Temporal', W_MB)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Afect.', W_MA, 'der')}{RESET} {GRIS}│{RESET}"
    )
    print(f"  {GRIS}├{'─'*(W_MS+2)}┼{'─'*(W_MI+2)}┼{'─'*(W_MP+2)}┼{'─'*(W_MB+2)}┼{'─'*(W_MA+2)}┤{RESET}")
    max_mes = max(mes_cnt.values()) if mes_cnt else 1
    for mes, cnt in sorted(mes_cnt.items()):
        pct = cnt / t_validos * 100
        bar = barra_coloreada(cnt, max_mes, W_MB, AZUL)
        print(
            f"  {GRIS}│{RESET} {ajustar_col(mes, W_MS)} "
            f"{GRIS}│{RESET} {ajustar_col(cnt, W_MI, 'der')} "
            f"{GRIS}│{RESET} {ajustar_col(f'{pct:.1f}%', W_MP, 'der')} "
            f"{GRIS}│{RESET} {bar} "
            f"{GRIS}│{RESET} {ajustar_col(mes_imp[mes], W_MA, 'der')} {GRIS}│{RESET}"
        )
    print(f"  {GRIS}└{'─'*(W_MS+2)}┴{'─'*(W_MI+2)}┴{'─'*(W_MP+2)}┴{'─'*(W_MB+2)}┴{'─'*(W_MA+2)}┘{RESET}")


def sec_tecnicos(res, agg):
    t_validos = len(res["validos"])
    W_TR, W_TN, W_TI, W_TP, W_TA = 2, 38, 7, 7, 11
    titulo_seccion(9, "TÉCNICOS CON MAYOR CARGA (CONTACTOS VÁLIDOS)")
    print(f"  {GRIS}┌{'─'*(W_TR+2)}┬{'─'*(W_TN+2)}┬{'─'*(W_TI+2)}┬{'─'*(W_TP+2)}┬{'─'*(W_TA+2)}┐{RESET}")
    print(
        f"  {GRIS}│{RESET} {NEGRITA}{ajustar_col('#', W_TR, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Técnico / Contacto', W_TN)}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Incid.', W_TI, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('%', W_TP, 'der')}{RESET} "
        f"{GRIS}│{RESET} {NEGRITA}{ajustar_col('Afectados', W_TA, 'der')}{RESET} {GRIS}│{RESET}"
    )
    print(f"  {GRIS}├{'─'*(W_TR+2)}┼{'─'*(W_TN+2)}┼{'─'*(W_TI+2)}┼{'─'*(W_TP+2)}┼{'─'*(W_TA+2)}┤{RESET}")
    for idx, (nom, cnt) in enumerate(agg["tec_cnt"].most_common(5), start=1):
        pct = cnt / t_validos * 100
        print(
            f"  {GRIS}│{RESET} {ajustar_col(idx, W_TR, 'der')} "
            f"{GRIS}│{RESET} {ajustar_col(nom, W_TN)} "
            f"{GRIS}│{RESET} {ajustar_col(cnt, W_TI, 'der')} "
            f"{GRIS}│{RESET} {ajustar_col(f'{pct:.1f}%', W_TP, 'der')} "
            f"{GRIS}│{RESET} {ajustar_col(agg['tec_imp'][nom], W_TA, 'der')} {GRIS}│{RESET}"
        )
    print(f"  {GRIS}└{'─'*(W_TR+2)}┴{'─'*(W_TN+2)}┴{'─'*(W_TI+2)}┴{'─'*(W_TP+2)}┴{'─'*(W_TA+2)}┘{RESET}")
    print(
        f"  {GRIS}  Estado de asignación -> Sin asignar: {AMARILLO}{agg['sin_asignar']}{GRIS} | "
        f"Contactos corruptos/ilegibles filtrados: {ROJO}{res['tecnicos_corruptos']}{RESET}"
    )


def informe_completo(res, agg):
    sec_auditoria(res, agg)
    sec_kpis(res, agg)
    sec_categorias(res, agg)
    sec_equipos(res, agg)
    sec_departamentos(res, agg)
    sec_ubicaciones(res, agg)
    sec_reincidentes(res, agg)
    sec_mensual(res, agg)
    sec_tecnicos(res, agg)


# ----------------------------------------------------------------------------
# LOCALIZACIÓN DEL XML (según la estructura data/ + src/)
# ----------------------------------------------------------------------------

# ----------------------------------------------------------------------------
# MENÚ INTERACTIVO
# ----------------------------------------------------------------------------
def generar_matriz_qr(url):
    """Devuelve la matriz del QR (lista de listas de bool, True = módulo oscuro).
    Requiere la librería 'qrcode', gestionada por startup.py"""
    import qrcode  # import perezoso: el resto del programa funciona sin ella
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        border=0,
    )
    qr.add_data(url)
    qr.make(fit=True)
    return qr.get_matrix()


def renderizar_qr(matriz, borde=2):
    """Convierte la matriz en líneas de texto usando medios bloques (▀ ▄ █).
    Cada carácter equivale a 2 filas del QR, así queda cuadrado en consola.
    Se pinta negro sobre fondo blanco (con zona de silencio) para que sea
    legible también en terminales con tema oscuro."""
    n = len(matriz)
    total = n + 2 * borde
    # Matriz con borde blanco (False = claro)
    g = [[False] * total for _ in range(total)]
    for y in range(n):
        for x in range(n):
            g[y + borde][x + borde] = bool(matriz[y][x])
    if total % 2:                      # número par de filas para emparejar
        g.append([False] * total)

    lineas = []
    for y in range(0, len(g), 2):
        fila = ""
        for x in range(total):
            arriba, abajo = g[y][x], g[y + 1][x]
            if arriba and abajo:
                fila += "█"
            elif arriba:
                fila += "▀"
            elif abajo:
                fila += "▄"
            else:
                fila += " "
        lineas.append(f"\033[30;107m{fila}{RESET}")
    return lineas


def mostrar_qr(url=None):
    """Muestra en consola el código QR de la web del proyecto."""
    url = url or obtener_url_web()
    try:
        if faltantes(('qrcode',)):
            python = preparar('qrcode')
            # Un proceso limpio usa las dependencias recién instaladas sin cerrar el menú.
            subprocess.run([str(python), str(Path(__file__).resolve()),
                            '--qr', '--url-web', url], check=True)
            return True
        matriz = generar_matriz_qr(url)
    except Exception as err:
        print(f"\n  {ROJO}[-] No se pudo generar el QR: {err}{RESET}")
        return False

    lineas = renderizar_qr(matriz)
    print(f"\n  {NEGRITA}{CIAN}CÓDIGO QR DE LA WEB DEL PROYECTO{RESET}\n")
    for ln in lineas:
        print(f"      {ln}")
    print(f"\n  {GRIS}Escanéalo con el móvil  ->  {url}{RESET}")
    return True


def abrir_qr(*_):
    """Opción de menú: solo muestra el QR."""
    mostrar_qr()


# ----------------------------------------------------------------------------
# PROCESAMIENTO ESPECÍFICO DE LA WEB (integrado desde el generador anterior).
# Conserva la auditoría de campos, idiomas, correcciones y registros descartados.
# La exportación JSON oficial sigue siendo responsabilidad del ejercicio 4.
# ----------------------------------------------------------------------------
CAMPS = [
    "marca_temporal", "data_de_la_incidencia", "usuari_afectat", "departament",
    "tipus_dequip", "ubicacio", "numero_dinventari", "categoria_de_lavaria",
    "descripcio_de_la_incidencia", "usuaris_afectats", "contacte_del_tecnic_assignat",
]
CATEGORICS = ["departament", "tipus_dequip", "categoria_de_lavaria"]

# ════════════════════════════════════════════════════════════════════════════
# 1. LECTURA ROBUSTA DE L'XML
# ════════════════════════════════════════════════════════════════════════════

# Caràcters que XML 1.0 no permet (control, surrogates...)
_XML_PROHIBITS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def llegir_xml(ruta):
    """Torna una llista de diccionaris.

    Primer intenta llegir en streaming amb iterparse (poca memòria encara que
    el fitxer sigui enorme). Si l'XML està trencat, el repara i ho torna a provar.
    """
    try:
        registres = []
        for _, elem in ET.iterparse(ruta, events=("end",)):
            if elem.tag == "incidencia":
                r = {"id": elem.get("id", str(len(registres) + 1))}
                for camp in CAMPS:
                    r[camp] = elem.findtext(camp) or ""
                registres.append(r)
                elem.clear()                       # alliberar memòria del node
        return registres
    except ET.ParseError:
        pass

    with open(ruta, "rb") as f:
        text = f.read().decode("utf-8", errors="replace")   # bytes no UTF-8 → �
    text = _XML_PROHIBITS.sub("", text)
    text = re.sub(r"&(?!#\d+;|#x[0-9a-fA-F]+;|[a-zA-Z]+;)", "&amp;", text)
    try:
        arrel = ET.fromstring(text.encode("utf-8"))
    except ET.ParseError:
        return llegir_xml_a_ma(text)
    registres = []
    for inc in arrel.iter("incidencia"):
        r = {"id": inc.get("id", str(len(registres) + 1))}
        for camp in CAMPS:
            r[camp] = inc.findtext(camp) or ""
        registres.append(r)
    return registres


def llegir_xml_a_ma(text):
    """Últim recurs: extreure les incidències amb expressions regulars."""
    registres = []
    for m in re.finditer(r'<incidencia(?:\s+id="([^"]*)")?>(.*?)</incidencia>', text, re.S):
        r = {"id": m.group(1) or str(len(registres) + 1)}
        for camp in CAMPS:
            c = re.search(rf"<{camp}>(.*?)</{camp}>", m.group(2), re.S)
            r[camp] = html.unescape(c.group(1)) if c else ""
        registres.append(r)
    return registres


# ════════════════════════════════════════════════════════════════════════════
# 2. DESCODIFICACIÓ I NETEJA DE TEXT
# ════════════════════════════════════════════════════════════════════════════

_RE_BIN = re.compile(r"[01]{8}(?: [01]{8})*")
_RE_OCT = re.compile(r"[0-3][0-7]{2}(?: [0-3][0-7]{2})+")
_RE_HEX = re.compile(r"[0-9a-fA-F]{2}(?: [0-9a-fA-F]{2})+")
_RE_B64 = re.compile(r"[A-Za-z0-9+/]{8,}={0,2}")
_RE_ESC = re.compile(r"\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|U[0-9a-fA-F]{8}|[ntr])")
_RE_EMBOLCALL = re.compile(r'^"(.*)";\s*,\\\s*«»$', re.S)
_MORSE = dict(zip(
    ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- "
    "-..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----. .-.-.- --..-- -....- "
    "..--.. -.-.-- .----. -..-. ---... -.--. -.--.-".split(),
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,-?!'/:()"))
_INVISIBLES = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff\u00ad\ufe0e\ufe0f\u034f"))

# Lletres ciríl·liques que semblen llatines (homoglifs)
_HOMOGLIFS = str.maketrans({
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P",
    "С": "C", "Т": "T", "Х": "X", "а": "a", "е": "e", "о": "o", "р": "p", "с": "c",
    "у": "y", "х": "x", "і": "i", "І": "I", "ј": "j", "ѕ": "s", "ԁ": "d", "ӏ": "l",
})


def _text_llegible(t):
    """Comprova que un text descodificat té sentit (no són bytes aleatoris)."""
    if not t or "\ufffd" in t:
        return False
    imprimibles = sum(ch.isprintable() or ch in "\n\t" for ch in t)
    lletres = sum(ch.isalpha() or ch.isspace() or ch in ".,-'’:()" or ch.isdigit() for ch in t)
    return imprimibles == len(t) and lletres / len(t) > 0.8


def _bytes_a_text(nombres):
    try:
        t = bytes(nombres).decode("utf-8")
    except (UnicodeDecodeError, ValueError):
        return None
    return t if _text_llegible(t) else None


def descodificar(text):
    """Torna (text_net, [trucs_detectats])."""
    trucs = []
    t = (text or "").strip()

    for _ in range(4):          # pot haver-hi codificacions dins de codificacions
        anterior = t

        m = _RE_EMBOLCALL.match(t)                      # "X"; ,\ «»
        if m:
            t = m.group(1).strip(); trucs.append("cometes/brossa")

        if "&#" in t or re.search(r"&[a-z]+;", t):      # &#67;&#117;...
            nou = html.unescape(t)
            if nou != t:
                t = nou; trucs.append("entitats HTML")

        if _RE_BIN.fullmatch(t):                        # 01000001 01101100 ...
            d = _bytes_a_text(int(x, 2) for x in t.split())
            if d: t = d; trucs.append("binari")
        elif _RE_OCT.fullmatch(t):                      # 103 141 142 ...
            d = _bytes_a_text(int(x, 8) for x in t.split())
            if d: t = d; trucs.append("octal")
        elif _RE_HEX.fullmatch(t):                      # 4c 61 6c 6f ...
            d = _bytes_a_text(int(x, 16) for x in t.split())
            if d: t = d; trucs.append("hexadecimal")
        elif _RE_B64.fullmatch(t) and len(t) % 4 == 0:  # QWx0YXZldXM=
            try:
                d = _bytes_a_text(base64.b64decode(t, validate=True))
            except (binascii.Error, ValueError):
                d = None
            if d and d != t:
                t = d; trucs.append("base64")

        fitxes = t.split()                              # .- -... --- ..- -  (Morse)
        if len(fitxes) >= 3 and sum(f in _MORSE or f == "/" for f in fitxes) / len(fitxes) > 0.8:
            linies = []
            for linia in t.split("\n"):
                paraules = [w.split() for w in linia.split("/")]
                linies.append(" ".join("".join(_MORSE.get(l, l) for l in w) for w in paraules))
            t = "\n".join(linies).capitalize()
            trucs.append("Morse")

        if _RE_ESC.search(t):                           # \xe9  \u039c  \n
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    nou = codecs.decode(t.encode("latin-1", "backslashreplace"), "unicode_escape")
                if nou != t:
                    t = nou; trucs.append("seqüències d'escapament")
            except (UnicodeDecodeError, ValueError):
                pass

        if t == anterior:
            break

    # Caràcters invisibles (espais d'amplada zero, selectors de variació...)
    nou = t.translate(_INVISIBLES)
    if nou != t:
        t = nou; trucs.append("caràcters invisibles")

    # Text "zalgo": massa marques diacrítiques combinades
    nfd = unicodedata.normalize("NFD", t)
    marques = sum(1 for ch in nfd if unicodedata.combining(ch))
    bases = sum(1 for ch in nfd if not unicodedata.combining(ch) and not ch.isspace())
    if bases and marques / bases > 0.35:
        t = "".join(ch for ch in nfd if not unicodedata.combining(ch))
        trucs.append("text zalgo")

    # Lletres matemàtiques 𝓒𝓸𝓷, amplada completa Ｃｏｎ...
    nou = unicodedata.normalize("NFKC", t)
    if nou != unicodedata.normalize("NFC", t):
        trucs.append("Unicode estilitzat")
    t = nou

    # Homoglifs: només a les paraules que barregen lletres llatines i ciríl·liques
    # (així un text rus de veritat, com "Компьютер не включается", no es toca)
    def _paraula(m):
        w = m.group(0)
        if re.search(r"[A-Za-zÀ-ÿ]", w) and re.search(r"[\u0400-\u04FF]", w):
            return w.translate(_HOMOGLIFS)
        return w
    nou = re.sub(r"\w+", _paraula, t)
    # ...i paraules d'una sola lletra ("а", "О") dins d'una frase en alfabet llatí
    if len(re.findall(r"[A-Za-zÀ-ÿ]", nou)) > 2 * len(re.findall(r"[\u0400-\u04FF]", nou)):
        nou = re.sub(r"(?<!\w)[АаОоЕеСсУуІі](?!\w)", lambda m: m.group(0).translate(_HOMOGLIFS), nou)
    if nou != t:
        t = nou; trucs.append("homoglifs ciríl·lics")

    # Emojis i símbols pictogràfics
    nou = "".join(ch for ch in t if unicodedata.category(ch) not in ("So", "Cs", "Co", "Cn")
                  and (unicodedata.category(ch) != "Cc" or ch in "\n\t"))
    if nou != t:
        t = nou; trucs.append("emojis")

    # Signes repetits al final: "INV-21011!!!", "CONFIGURACIÓ!!!"
    nou = re.sub(r"\s*!{2,}$", "", t)
    if nou != t:
        t = nou; trucs.append("majúscules/signes")

    # Espais
    t = re.sub(r"[ \t\u3000]+", " ", t)
    t = re.sub(r"\s*\n\s*", "\n", t).strip()
    return t, trucs


# Per comparar: tot en minúscules i els homoglifs ciríl·lics passats a llatí
_HOMOGLIFS_CLAU = str.maketrans("аеорсухіјѕԁӏкмнтв", "aeopcyxijsdlkmhtb")


def clau(text):
    """Clau per comparar valors: sense accents ni majúscules, només lletres i números."""
    t = unicodedata.normalize("NFKD", text.casefold()).translate(_HOMOGLIFS_CLAU)
    return re.sub(r"[\W_]", "", "".join(ch for ch in t if not unicodedata.combining(ch)))


# ════════════════════════════════════════════════════════════════════════════
# 3. DETECCIÓ D'IDIOMA (heurística, sense llibreries)
# ════════════════════════════════════════════════════════════════════════════

_PARAULES = {
    "ca": "amb molt no s l d el la es queda encén equip ratolí teclat so escolta impressora "
          "connexió té sovint arrencar errors iniciar sessió imprimeix fa soroll estrany senyal "
          "negre blava reconeix respon encalla paper",
    "es": "con muy no se el la queda enciende equipo ratón teclado sonido oye impresora conexión "
          "tiene menudo arrancar errores iniciar sesión imprime hace ruido extraño señal negro azul "
          "reconoce responde atasca papel funciona lento",
    "en": "the is not does with no keyboard mouse screen printer sound turn on slow internet connection "
          "error errors login black blue noise strange signal paper jams recognised recognized",
    "pt": "não o a com muito teclado ecrã tela impressora som liga devagar ligação conexão "
          "reconhecido deteta sinal papel encrava",
    "fr": "ne pas le la l s allume avec très clavier écran imprimante son lent connexion "
          "reconnu détecte signal bourre papier",
    "it": "non si il la con molto tastiera schermo stampante audio sente lento connessione "
          "nessuna riconosciuta rileva segnale inceppa carta",
    "de": "der die das nicht wird mit sehr tastatur bildschirm drucker ton langsam keine "
          "verbindung erkannt signal papier",
}
_PARAULES = {k: set(v.split()) for k, v in _PARAULES.items()}
_ESCRIPTURES = [
    (r"[\u3040-\u30ff]", "ja"), (r"[\uac00-\ud7af]", "ko"), (r"[\u4e00-\u9fff]", "zh"),
    (r"[\u0400-\u04ff]", "ru"), (r"[\u0600-\u06ff]", "ar"), (r"[\u0370-\u03ff]", "el"),
    (r"[\u1200-\u137f]", "am"), (r"[\u0590-\u05ff]", "he"), (r"[\u0e00-\u0e7f]", "th"),
    (r"[\u0900-\u097f]", "hi"),
]


def detectar_idioma(text):
    primer = text.split("\n")[0]
    for patro, codi in _ESCRIPTURES:        # japonès abans que xinès (comparteixen kanji)
        if re.search(patro, primer):
            return codi
    paraules = re.findall(r"[a-zà-ÿ]+", primer.lower().replace("’", "'").replace("'", " "))
    if not paraules:
        return "?"
    punts = {codi: sum(p in conj for p in paraules) for codi, conj in _PARAULES.items()}
    millor = max(punts, key=punts.get)
    return millor if punts[millor] else "?"


IDIOMES = {"ca": "Català", "es": "Castellà", "en": "Anglès", "pt": "Portuguès", "fr": "Francès",
           "it": "Italià", "de": "Alemany", "ja": "Japonès", "zh": "Xinès", "ko": "Coreà",
           "ru": "Rus", "ar": "Àrab", "el": "Grec", "am": "Amhàric/Ge'ez", "he": "Hebreu",
           "th": "Tai", "hi": "Hindi", "?": "Desconegut"}


# ════════════════════════════════════════════════════════════════════════════
# 3b. PROBLEMES CANÒNICS: la mateixa avaria escrita en 12 idiomes
# ════════════════════════════════════════════════════════════════════════════
# Cada problema té un identificador i la frase amb què apareix en cada idioma.
# Així "No reconeix el teclat", "キーボードが認識されない" i "Die Tastatur wird nicht
# erkannt" compten com EL MATEIX problema, i podem traduir qualsevol descripció.

PROBLEMES = {
    "pantalla_blava": {"ca": "Pantalla blava en arrencar", "es": "Pantalla azul al arrancar", "en": "Blue screen on startup"},
    "teclat": {"ca": "No reconeix el teclat", "es": "No reconoce el teclado", "en": "The keyboard isn't recognised",
               "fr": "Le clavier n'est pas reconnu", "pt": "O teclado não é reconhecido", "de": "Die Tastatur wird nicht erkannt",
               "it": "La tastiera non viene riconosciuta", "el": "Το πληκτρολόγιο δεν αναγνωρίζεται", "ru": "Клавиатура не распознаётся",
               "ja": "キーボードが認識されない", "zh": "无法识别键盘", "ar": "لوحة المفاتيح غير معروفة"},
    "impressora_paper": {"ca": "La impressora s'encalla amb el paper", "es": "La impresora se atasca con el papel", "en": "The printer keeps jamming",
               "fr": "L'imprimante bourre le papier", "pt": "A impressora encrava o papel", "de": "Der Drucker hat einen Papierstau",
               "it": "La stampante inceppa la carta", "el": "Ο εκτυπωτής μπλοκάρει το χαρτί", "ru": "Принтер зажёвывает бумагу",
               "ja": "プリンターが紙詰まりする", "zh": "打印机卡纸", "ar": "الطابعة تعلق الورق"},
    "soroll": {"ca": "Fa un soroll estrany", "es": "Hace un ruido extraño", "en": "It makes a strange noise"},
    "wifi": {"ca": "La Wi-Fi es desconnecta sovint", "es": "La Wi-Fi se desconecta a menudo", "en": "The Wi-Fi keeps disconnecting"},
    "pantalla_negra": {"ca": "La pantalla es queda en negre", "es": "La pantalla se queda en negro", "en": "The screen stays black",
               "fr": "L'écran reste noir", "pt": "O ecrã fica preto", "de": "Der Bildschirm bleibt schwarz",
               "it": "Lo schermo resta nero", "el": "Η οθόνη μένει μαύρη", "ru": "Экран остаётся чёрным",
               "ja": "画面が真っ暗のまま", "zh": "屏幕一直是黑的", "ar": "الشاشة تبقى سوداء"},
    "projector": {"ca": "El projector no detecta el senyal HDMI", "es": "El proyector no detecta la señal HDMI",
               "en": "The projector doesn't detect the HDMI signal", "fr": "Le projecteur ne détecte pas le signal HDMI",
               "pt": "O projetor não deteta o sinal HDMI", "de": "Der Beamer erkennt das HDMI-Signal nicht",
               "it": "Il proiettore non rileva il segnale HDMI", "el": "Ο προβολέας δεν ανιχνεύει σήμα HDMI",
               "ru": "Проектор не видит сигнал HDMI", "ja": "プロジェクターがHDMI信号を検出しない", "zh": "投影仪检测不到HDMI信号",
               "ar": "جهاز العرض لا يكتشف إشارة HDMI"},
    "so": {"ca": "No s'escolta el so", "es": "No se oye el sonido", "en": "There's no sound", "fr": "Il n'y a pas de son",
               "pt": "Não há som", "de": "Es gibt keinen Ton", "it": "Non si sente l'audio", "el": "Δεν ακούγεται ήχος",
               "ru": "Нет звука", "ja": "音が出ない", "zh": "没有声音", "ar": "لا يوجد صوت"},
    "no_encen": {"ca": "No s'encén l'equip", "es": "El equipo no se enciende", "en": "The computer won't turn on",
               "fr": "L'ordinateur ne s'allume pas", "pt": "O computador não liga", "de": "Der Computer lässt sich nicht einschalten",
               "it": "Il computer non si accende", "el": "Ο υπολογιστής δεν ανάβει", "ru": "Компьютер не включается",
               "ja": "パソコンの電源が入らない", "zh": "电脑无法开机", "ar": "الحاسوب لا يعمل"},
    "internet": {"ca": "No té connexió a Internet", "es": "No tiene conexión a Internet", "en": "No Internet connection",
               "fr": "Pas de connexion Internet", "pt": "Sem ligação à Internet", "de": "Keine Internetverbindung",
               "it": "Nessuna connessione a Internet", "el": "Δεν υπάρχει σύνδεση στο Διαδίκτυο", "ru": "Нет подключения к Интернету",
               "ja": "インターネットに接続できない", "zh": "无法连接互联网", "ar": "لا يوجد اتصال بالإنترنت"},
    "color": {"ca": "No imprimeix en color", "es": "No imprime en color", "en": "It doesn't print in colour"},
    "ratoli": {"ca": "El ratolí no respon", "es": "El ratón no responde", "en": "The mouse doesn't respond"},
    "sessio": {"ca": "Errors en iniciar sessió", "es": "Errores al iniciar sesión", "en": "Errors when signing in"},
    "lent": {"ca": "Funciona molt lent", "es": "Funciona muy lento", "en": "It's running very slowly",
               "fr": "Il fonctionne très lentement", "pt": "Funciona muito devagar", "de": "Er läuft sehr langsam",
               "it": "Funziona molto lentamente", "el": "Λειτουργεί πολύ αργά", "ru": "Работает очень медленно",
               "ja": "動作がとても遅い", "zh": "运行非常慢", "ar": "يعمل ببطء شديد"},
}
# Índex invers: clau(frase) → (problema, idioma, frase ben escrita)
_INDEX_PROBLEMES = {}
for _pid, _variants in PROBLEMES.items():
    for _idioma, _frase in _variants.items():
        _INDEX_PROBLEMES.setdefault(clau(_frase), (_pid, _idioma, _frase))


def analitzar_descripcio(text):
    """Divideix la descripció en frases i reconeix cada problema.

    Torna (descripció ben escrita, [problemes], [idiomes], canviat?).
    Les frases que no són al diccionari es deixen tal qual i compten com a
    problema propi (text lliure).
    """
    frases, problemes, idiomes = [], [], []
    for frase in re.split(r"[.\n。]+", text):
        frase = frase.strip()
        if len(frase) < 2:
            continue
        trobat = _INDEX_PROBLEMES.get(clau(frase))
        if trobat:
            pid, idioma, neta = trobat
            frases.append(neta); problemes.append(pid); idiomes.append(idioma)
        else:
            frases.append(frase); problemes.append(frase)
            idiomes.append(detectar_idioma(frase))
    nova = ". ".join(frases) + ("." if len(frases) > 1 else "")
    original = re.sub(r"\s*[.\n。]+\s*", ". ", text).strip(" .") + ("." if len(frases) > 1 else "")
    return nova, problemes, idiomes, nova != original


# ════════════════════════════════════════════════════════════════════════════
# 4. NETEJA + VALIDACIÓ  (DADES → INFORMACIÓ)
# ════════════════════════════════════════════════════════════════════════════

def _data(text):
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:\s+(\d{1,2}):(\d{2}):(\d{2}))?", text.strip())
    if not m:
        return None
    try:
        nums = [int(x) if x else 0 for x in m.groups()]
        return dt.datetime(nums[2], nums[1], nums[0], nums[3], nums[4], nums[5])
    except ValueError:
        return None


def processar(registres):
    # a) Descodificar tots els camps
    for r in registres:
        r["original"] = {c: r[c] for c in CAMPS}
        r["trucs"] = {}
        for c in CAMPS:
            net, trucs = descodificar(r[c])
            r[c] = net
            if trucs:
                r["trucs"][c] = trucs

    # b) Valors canònics dels camps categòrics: els que apareixen 3+ vegades
    canonics = {}
    for c in CATEGORICS:
        per_clau = collections.defaultdict(collections.Counter)
        for r in registres:
            per_clau[clau(r[c])][r[c]] += 1
        canonics[c] = {k: cnt.most_common(1)[0][0]
                       for k, cnt in per_clau.items() if k and sum(cnt.values()) >= 3}

    # Números d'inventari: "iNv-03221", "INV 86813" → "INV-03221", "INV-86813"
    for r in registres:
        m = re.fullmatch(r"(?i)\s*inv\s*[-_ ]?\s*(\d+)\s*", r["numero_dinventari"])
        if m and r["numero_dinventari"] != f"INV-{m.group(1)}":
            r["numero_dinventari"] = f"INV-{m.group(1)}"
            r["trucs"].setdefault("numero_dinventari", []).append("majúscules/signes")

    # Ubicacions: unificar variants ("LABORATORI 0.18!!!", "aUlA 3.12" → la forma més habitual)
    variants = collections.defaultdict(collections.Counter)
    for r in registres:
        variants[clau(r["ubicacio"])][r["ubicacio"]] += 1
    paraules = collections.Counter(w for r in registres for w in r["ubicacio"].split()[:1])
    for r in registres:
        # primer les variants amb majúscules "normals", i d'aquestes la més freqüent
        forma = max(variants[clau(r["ubicacio"])].items(),
                    key=lambda kv: (not (kv[0].isupper() or re.search(r"[a-z][A-Z]", kv[0])
                                         or kv[0].endswith("!")), kv[1]))[0]
        if forma == r["ubicacio"] and (r["ubicacio"].isupper() or re.search(r"[a-z][A-Z]", r["ubicacio"])
                                       or r["ubicacio"].endswith("!")):
            # Si no hi ha cap variant neta, reconstruir-la: "Aula 3.12"
            m = re.match(r"(\w+)\W*\s+([\d.]+)", r["ubicacio"])
            if m:
                nom = max((w for w in paraules if w.casefold() == m.group(1).casefold()),
                          key=paraules.get, default=m.group(1).capitalize())
                forma = f"{nom} {m.group(2)}"
        if forma != r["ubicacio"]:
            r["trucs"].setdefault("ubicacio", []).append("majúscules/signes")
            r["ubicacio"] = forma

    # c) Validar
    vistos = {}
    for r in registres:
        errors, avisos = [], []
        for c in CATEGORICS:
            k = clau(r[c])
            if k in canonics[c]:
                if r[c] != canonics[c][k]:
                    r["trucs"].setdefault(c, []).append("majúscules/signes")
                r[c] = canonics[c][k]
            else:
                errors.append(f"{c}: valor desconegut")

        marca = _data(r["marca_temporal"])
        data = _data(r["data_de_la_incidencia"])
        r["_marca"], r["_data"] = marca, data
        if data is None:
            errors.append("data il·legible")
        elif data.date() > dt.date.today():
            errors.append(f"data al futur (any {data.year})")
        elif data.year < 2000:
            errors.append(f"data impossible (any {data.year})")
        elif marca and data.date() > marca.date():
            errors.append(f"data al futur (any {data.year})")
        elif marca and (marca - data).days > 365:
            avisos.append("incidència de fa més d'un any")

        try:
            n = int(r["usuaris_afectats"])
            r["_usuaris"] = n
            if not 1 <= n <= 200:
                errors.append(f"usuaris afectats fora de rang ({n})")
        except ValueError:
            r["_usuaris"] = None
            errors.append("usuaris afectats no numèric")

        for c in CAMPS:
            limit = 1000 if c == "descripcio_de_la_incidencia" else 120
            if len(r[c]) > limit:
                errors.append(f"{c}: text massa llarg ({len(r[c])} caràcters, spam)")
        if len(re.findall(r"[^\W\d_]", r["descripcio_de_la_incidencia"])) < 4:
            errors.append("descripció buida o sense sentit")
        if re.search(r"<\s*\w+[^>]*>|alert\s*\(|<script", " ".join(r[c] for c in CAMPS), re.I):
            avisos.append("possible intent d'injecció de codi")
        if not re.fullmatch(r"INV-\d{5}", r["numero_dinventari"]):
            avisos.append("número d'inventari amb format no estàndard")

        if not errors and r["_data"]:
            clau_dup = (r["_data"].date(), r["numero_dinventari"], r["categoria_de_lavaria"],
                        clau(r["descripcio_de_la_incidencia"]))
            if clau_dup in vistos:
                errors.append(f"registre duplicat (igual que #{vistos[clau_dup]})")
            else:
                vistos[clau_dup] = r["id"]

        r["errors"], r["avisos"] = errors, avisos
        r["valida"] = not errors
        if len(r["descripcio_de_la_incidencia"]) <= 1000:
            nova, r["problemes"], idiomes, canviat = analitzar_descripcio(r["descripcio_de_la_incidencia"])
            if canviat:
                r["descripcio_de_la_incidencia"] = nova
                r["trucs"].setdefault("descripcio_de_la_incidencia", []).append("majúscules/signes")
        else:
            r["problemes"], idiomes = [], [detectar_idioma(r["descripcio_de_la_incidencia"])]
        r["idiomes"] = list(dict.fromkeys(idiomes)) or ["?"]      # sense repetits, en ordre
        r["idioma"] = r["idiomes"][0]
        r["corregida"] = bool(r["trucs"])
    return registres


# Tipus d'espai: la mateixa paraula en diferents idiomes → nom en català
_ESPAIS = {
    "Aula": "aula 教室 аудитория αίθουσα αιθουσα classroom",
    "Sala": "sala salle 会議室 قاعة raum room",
    "Despatx": "despatx кабинет 办公室 γραφείο γραφειο مكتب gabinete bureau büro ufficio despacho office",
    "Laboratori": "laboratori laboratorio labor lab",
}
_ESPAIS = {w: nom for nom, paraules in _ESPAIS.items() for w in paraules.split()}


def tipus_espai(ubicacio):
    paraula = (ubicacio.split() or ["?"])[0]
    return _ESPAIS.get(paraula.casefold(), paraula)

def registro_para_web(r):
    return {
        "id": r["id"], "valida": r["valida"], "errors": r["errors"], "avisos": r["avisos"],
        "trucs": r["trucs"], "idioma": r["idioma"], "idiomes": r["idiomes"], "problemes": r["problemes"],
        "data": r["_data"].strftime("%Y-%m-%d") if r["_data"] else "",
        "marca": r["_marca"].strftime("%Y-%m-%d %H:%M") if r["_marca"] else "",
        "usuaris": r["_usuaris"], "espai": tipus_espai(r["ubicacio"]),
        **{c: r[c] for c in CAMPS},
        "original": r["original"],
    }


def json_seguro_para_html(valor):
    """Serializa datos del XML, sin permitir que cierren una etiqueta script."""
    return (json.dumps(valor, ensure_ascii=True, separators=(",", ":"))
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


def generar_html_web(ruta_xml, destino, *, demo=False, local=True):
    """Genera un HTML autónomo desde el XML y las plantillas externas.

    No necesita un JSON intermedio, servidor, conexión ni paquetes externos.
    Los registros y la marca de demostración se calculan en cada ejecución.
    """
    plantilla = (CARPETA_WEB / "TA04_3_2_plantilla.html").read_text(encoding="utf-8")
    css = (CARPETA_WEB / "TA04_3_3_style.css").read_text(encoding="utf-8")
    registros = processar(llegir_xml(ruta_xml))
    problemas = {pid: {k: v[k] for k in ("ca", "es", "en")} for pid, v in PROBLEMES.items()}
    valores = {
        "/*__DADES__*/[]": json_seguro_para_html([registro_para_web(r) for r in registros]),
        "/*__PROBLEMES__*/{}": json_seguro_para_html(problemas),
        "/*__DEMO__*/false": json_seguro_para_html(bool(demo)),
        "/*__LOCAL__*/true": json_seguro_para_html(bool(local)),
        '<link rel="stylesheet" href="TA04_3_3_style.css">': '<style>\n' + css + '\n</style>',
    }
    for marca in valores:
        if plantilla.count(marca) != 1:
            raise ValueError(f"Marca de plantilla ausente o duplicada: {marca}")
    # Una sola sustitución: el contenido procedente del XML nunca se interpreta como plantilla.
    patron = re.compile("|".join(re.escape(marca) for marca in valores))
    documento = patron.sub(lambda m: valores[m.group(0)], plantilla)
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=destino.parent,
                                         delete=False) as f:
            temporal = Path(f.name)
            f.write(documento)
        os.replace(temporal, destino)
    finally:
        if temporal is not None and temporal.exists():
            temporal.unlink()
    print(f"Panel web generado: {destino} ({len(registros)} incidencias)")
    return destino.resolve()


def generar_web_local(ruta_xml, demo=False):
    """Las incidencias reales se quedan en la carpeta local ignorada por Git."""
    return generar_html_web(ruta_xml, CARPETA_WEB_LOCAL / "index.html", demo=demo)


def abrir_web_local(ruta_xml, demo=False):
    """Genera y abre el archivo HTML local sin ninguna petición de red."""
    try:
        ruta = generar_web_local(ruta_xml, demo=demo)
    except (OSError, ET.ParseError, ValueError) as err:
        print(f"  {ROJO}[!] No se pudo generar la web local: {err}{RESET}")
        return False
    try:
        ok = webbrowser.open(ruta.as_uri(), new=2)
    except (OSError, webbrowser.Error):
        ok = False
    if not ok:
        print(f"Abre manualmente este archivo en el navegador: {ruta}")
    return True


def abrir_web(ruta_xml):
    """Abre GitHub Pages; si falla, utiliza el HTML local generado desde el XML."""
    url = obtener_url_web()
    print(f"\n  {CIAN}[>] Comprobando la web del proyecto...{RESET}")
    try:
        if urlparse(url).scheme not in ("http", "https"):
            raise ValueError("La URL debe ser HTTP o HTTPS")
        with urlopen(url, timeout=3) as respuesta:
            disponible = 200 <= respuesta.status < 300
    except (OSError, ValueError):
        disponible = False
    if not disponible:
        print(f"  {AMARILLO}[!] Web no accesible. Abriendo en local...{RESET}")
        return abrir_web_local(ruta_xml)
    try:
        ok = webbrowser.open(url, new=2)
    except (OSError, webbrowser.Error):
        ok = False
    if not ok:
        print(f"  {AMARILLO}[!] No se pudo abrir la web pública. Generando la copia local...{RESET}")
        return abrir_web_local(ruta_xml)
    print(f"  {VERDE}[✔] Web abierta en tu navegador.{RESET} {url}")
    # El QR sigue disponible en la opción 12, sin instalar nada al abrir la web.
    return True


def dibujar_menu(estado, ruta_xml):
    """Dibuja el menú principal con estilo de tarjeta."""
    limpiar_pantalla()
    res = estado["res"]
    sub = f"Fuente: {os.path.basename(ruta_xml)}   |   Fecha: {HOY.strftime('%d/%m/%Y %H:%M')}"
    banner(sub)

    # Mini-resumen de estado
    t_val = len(res["validos"])
    pct = (t_val / res["total_leidos"] * 100) if res["total_leidos"] else 0
    barra = barra_coloreada(t_val, res["total_leidos"], 20, VERDE)
    print(
        f"\n  {GRIS}Datos cargados:{RESET} {BLANCO}{res['total_leidos']}{RESET} leídos  "
        f"{GRIS}|{RESET} {VERDE}{t_val}{RESET} válidos  "
        f"{GRIS}|{RESET} {ROJO}{sum(res['motivos_descarte'].values())}{RESET} descartados   {barra} {pct:.0f}%"
    )

    ancho_int = ANCHO_CAJA - 2
    print(f"\n  {GRIS}┌{'─' * ancho_int}┐{RESET}")
    print(f"  {GRIS}│{RESET} {NEGRITA}{ajustar_col('MENÚ PRINCIPAL  -  elige una opción', ancho_int - 2)}{RESET} {GRIS}│{RESET}")
    print(f"  {GRIS}├{'─' * ancho_int}┤{RESET}")
    for clave, color, nombre, desc, _ in OPCIONES:
        linea = (
            f"{color}{NEGRITA}[{clave:>2}]{RESET} "
            f"{BLANCO}{ajustar_col(nombre, 28)}{RESET} "
            f"{GRIS}{ajustar_col(desc, 43)}{RESET}"
        )
        print(f"  {GRIS}│{RESET} {linea} {GRIS}│{RESET}")
    print(f"  {GRIS}├{'─' * ancho_int}┤{RESET}")
    salir = f"{ROJO}{NEGRITA}[ 0]{RESET} {BLANCO}{ajustar_col('Salir', 28)}{RESET} {GRIS}{ajustar_col('Cerrar el panel', 43)}{RESET}"
    print(f"  {GRIS}│{RESET} {salir} {GRIS}│{RESET}")
    print(f"  {GRIS}└{'─' * ancho_int}┘{RESET}")


def recargar(estado, ruta_xml):
    """Vuelve a leer y procesar el XML."""
    print(f"\n  {CIAN}[i] Releyendo {ruta_xml.name}...{RESET}")
    estado["res"] = procesar_xml(str(ruta_xml))
    estado["agg"] = calcular_agregaciones(estado["res"]) if estado["res"]["validos"] else None
    print(f"  {VERDE}[✔] Datos recargados: {len(estado['res']['validos'])} registros válidos.{RESET}")


# (tecla, color, nombre, descripción, función)
OPCIONES = [
    ("1", VERDE,    "Informe completo",          "Todas las secciones seguidas",        informe_completo),
    ("2", CIAN,     "Auditoría de calidad",      "Leídos, válidos, descartados",        sec_auditoria),
    ("3", AMARILLO, "Resumen ejecutivo (KPIs)",  "Total, media, mediana y rango",       sec_kpis),
    ("4", VERDE,    "Categorías de avería",      "Hardware, Software, Xarxa...",        sec_categorias),
    ("5", CIAN,     "Tipos de equipo",           "Ordinador, Impressora, Monitor...",   sec_equipos),
    ("6", MAGENTA,  "Departamentos",             "Incidencias por departamento",        sec_departamentos),
    ("7", AMARILLO, "Top ubicaciones",           "Aulas/salas con más problemas",       sec_ubicaciones),
    ("8", ROJO,     "Equipos reincidentes",      "Inventarios con varias incidencias",  sec_reincidentes),
    ("9", AZUL,     "Evolución mensual",         "Tendencia por mes",                   sec_mensual),
    ("10", MAGENTA, "Técnicos",                  "Carga de trabajo por técnico",        sec_tecnicos),
    ("11", GRIS,    "Recargar datos",            "Vuelve a leer el XML",                "RECARGAR"),
    ("12", CIAN,    "Código QR de la web",       "Escanéalo con el móvil",              "QR"),
    ("13", BLANCO,  "Abrir la web del proyecto", "GitHub Pages o local si no hay acceso", "WEB"),
    ("14", VERDE, "Exportar a JSON", "Crear, sobrescribir o añadir por ID", "JSON"),
    ("15", CIAN, "Abrir web local (offline)", "Genera el panel sin conexión a Internet", "WEB_LOCAL"),
]


def menu_interactivo(ruta_xml):
    estado = {"res": procesar_xml(str(ruta_xml)), "agg": None}
    if estado["res"]["validos"]:
        estado["agg"] = calcular_agregaciones(estado["res"])
    acciones = {clave: fn for clave, _, _, _, fn in OPCIONES}

    while True:
        dibujar_menu(estado, ruta_xml.name)
        try:
            eleccion = input(f"\n  {NEGRITA}{CIAN}Opción >{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            eleccion = "0"

        if eleccion in ("0", "q", "Q", "salir"):
            print(f"\n  {VERDE}Hasta pronto 👋{RESET}\n")
            break

        accion = acciones.get(eleccion)
        if accion is None:
            print(f"\n  {ROJO}[!] Opción no válida. Elige un número del menú.{RESET}")
            pausa()
            continue

        limpiar_pantalla()
        if accion == "WEB":
            abrir_web(ruta_xml)
        elif accion == "WEB_LOCAL":
            abrir_web_local(ruta_xml)
        elif accion == "QR":
            abrir_qr()
        elif accion == "JSON":
            from TA04_4_incidencies import exportar_json, RUTA_JSON
            try:
                exportar_json([registro_para_web(r) for r in processar(llegir_xml(ruta_xml))], RUTA_JSON)
            except (OSError, ValueError) as err:
                print(f"Error JSON: {err}")
        elif accion == "RECARGAR":
            recargar(estado, ruta_xml)
        elif estado["agg"] is None:
            banner()
            print(f"\n  {ROJO}[!] No hay registros válidos para analizar.{RESET}")
            if eleccion in ("1", "2"):
                sec_auditoria(estado["res"], None)
        else:
            banner()
            accion(estado["res"], estado["agg"])
        pausa()


def main():
    parser = argparse.ArgumentParser(description="TA04_3: procesar XML y mostrar estadísticas")
    parser.add_argument("xml", nargs="?", help="Ruta del XML")
    parser.add_argument("-f", "--fitxer", help="Ruta del XML")
    parser.add_argument("--informe", action="store_true", help="Informe completo sin menú")
    parser.add_argument("--menu", action="store_true", help="Forzar menú interactivo")
    parser.add_argument("--qr", action="store_true", help="Mostrar QR sin leer el XML")
    parser.add_argument("--web-local", "--web", action="store_true", help="Generar y abrir el panel sin Internet")
    parser.add_argument("--generate-web", action="store_true", help="Generar el HTML local sin abrir el navegador")
    parser.add_argument("--demo", action="store_true", help="Marcar como demostración el HTML local generado con datos ficticios")
    parser.add_argument("--url-web", help="URL alternativa de GitHub Pages (también TA04_URL_WEB)")
    parser.add_argument("--json", nargs="?", const="", help="Exportar JSON (ruta opcional)")
    parser.add_argument("--json-mode", choices=["overwrite", "append"])
    args = parser.parse_args()
    if args.url_web:
        os.environ["TA04_URL_WEB"] = args.url_web
    if args.qr:
        return 0 if mostrar_qr() else 1
    try:
        ruta = localizar_xml(args.fitxer or args.xml)
        if args.web_local:
            return 0 if abrir_web_local(ruta, demo=args.demo) else 1
        elif args.generate_web:
            generar_web_local(ruta, demo=args.demo)
        elif args.json is not None:
            from TA04_4_incidencies import exportar_json, RUTA_JSON
            exportar_json([registro_para_web(r) for r in processar(llegir_xml(ruta))], args.json or RUTA_JSON, args.json_mode)
        elif args.menu or (not args.informe and sys.stdin.isatty() and sys.stdout.isatty()):
            menu_interactivo(ruta)
        else:
            res = procesar_xml(ruta)
            banner()
            if res["validos"]:
                informe_completo(res, calcular_agregaciones(res))
            else:
                sec_auditoria(res)
                print("No hay incidencias válidas para analizar.")
        return 0
    except (OSError, ET.ParseError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
