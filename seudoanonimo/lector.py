"""Lectura de planillas exportadas por plataformas (LMS, formularios).

Varias plataformas exportan .xls que en realidad son .xlsx, a veces con metadatos
rotos (por ejemplo, la dimensión «A1:@1»). Por eso se abre en modo completo, no en
modo de solo lectura, y se ignora la extensión.
"""
from __future__ import annotations

import csv
import io
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List

import openpyxl


def leer_tabla(ruta: str | Path, hoja: str | None = None) -> List[Dict[str, object]]:
    """Devuelve las filas como diccionarios {encabezado: valor}. Omite filas vacías."""
    ruta = Path(ruta)
    if ruta.suffix.lower() == ".csv":
        with open(ruta, encoding="utf-8-sig", newline="") as f:
            return [dict(r) for r in csv.DictReader(f)]
    if not zipfile.is_zipfile(ruta):
        raise ValueError(f"{ruta.name} no es un Excel moderno (.xlsx). Ábrelo y guárdalo como .xlsx o .csv.")
    with tempfile.TemporaryDirectory() as tmp:  # openpyxl exige extensión .xlsx
        copia = Path(tmp) / "entrada.xlsx"
        shutil.copy(ruta, copia)
        libro = openpyxl.load_workbook(copia, data_only=True)
        ws = libro[hoja] if hoja else libro.worksheets[0]
        filas = [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]
    if not filas:
        return []
    encabezados = [str(c).strip() if c is not None else f"col_{i}" for i, c in enumerate(filas[0])]
    return [dict(zip(encabezados, f)) for f in filas[1:]]


def hojas(ruta: str | Path) -> List[str]:
    ruta = Path(ruta)
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "entrada.xlsx"
        shutil.copy(ruta, copia)
        return openpyxl.load_workbook(copia, read_only=False).sheetnames


def columna(encabezados: List[str], contiene: str) -> str:
    """Encuentra la única columna cuyo encabezado contiene el texto dado."""
    candidatas = [h for h in encabezados if contiene.lower() in h.lower()]
    if len(candidatas) != 1:
        raise KeyError(f"Se esperaba 1 columna con «{contiene}», hay {len(candidatas)}: {candidatas[:3]}")
    return candidatas[0]


def a_csv(filas: List[Dict[str, object]]) -> str:
    if not filas:
        return ""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(filas[0].keys()))
    w.writeheader()
    w.writerows(filas)
    return buf.getvalue()
