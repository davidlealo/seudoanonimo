"""Revisión de riesgo antes de exportar: qué columnas parecen datos personales y
qué combinaciones de respuestas dejan a alguien identificable.

No reemplaza el criterio de una persona: avisa, no decide.
"""
from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Dict, Iterable, List

_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_RUT = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}\s*-\s*[\dkK]\b")
_TELEFONO = re.compile(r"(?:\+?56\s?)?9\s?\d{4}\s?\d{4}\b")

# Encabezados que suelen traer datos personales directos o cuasi identificadores
_DIRECTOS = ("rut", "run", "dni", "pasaporte", "correo", "email", "e-mail", "mail", "telefono",
             "celular", "fono", "whatsapp", "nombre", "apellido", "direccion", "domicilio", "usuario")
_CUASI = ("edad", "fecha de nacimiento", "nacimiento", "comuna", "ciudad", "region", "cargo",
          "sucursal", "estacion", "local", "sede", "colegio", "curso", "genero", "sexo",
          "nacionalidad", "empresa", "area", "departamento")


def _norm(t: object) -> str:
    t = unicodedata.normalize("NFD", str(t or "")).lower()
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def clasificar_columnas(filas: List[Dict[str, object]], muestra: int = 200) -> Dict[str, str]:
    """{columna: 'directo' | 'cuasi' | 'texto' | ''} según encabezado y contenido."""
    if not filas:
        return {}
    out = {}
    for col in filas[0].keys():
        h = _norm(col)
        valores = [str(f.get(col) or "") for f in filas[:muestra]]
        con_dato = sum(bool(_CORREO.search(v) or _RUT.search(v) or _TELEFONO.search(v)) for v in valores)
        largo = sum(len(v) for v in valores) / max(1, len(valores))
        # Una columna corta llena de correos o RUT es un dato directo; un texto largo que a
        # veces los menciona es texto libre: se limpia, no se saca.
        if any(p in h for p in _DIRECTOS) or (con_dato > len(valores) * 0.3 and largo <= 40):
            out[col] = "directo"
        elif any(p in h for p in _CUASI):
            out[col] = "cuasi"
        elif largo > 40:
            out[col] = "texto"
        else:
            out[col] = ""
    return out


def grupos_pequenos(filas: List[Dict[str, object]], columnas: Iterable[str], k: int = 5) -> Dict[str, int]:
    """Combinaciones de valores de las columnas dadas que tienen menos de k personas.

    Si una combinación (por ejemplo, comuna + cargo) tiene 1 o 2 personas, cualquiera
    que conozca el lugar puede saber quién respondió.
    """
    columnas = list(columnas)
    if not columnas:
        return {}
    conteo = Counter(" · ".join(str(f.get(c) or "") for c in columnas) for f in filas)
    return {combo: n for combo, n in conteo.items() if n < k}


def informe(filas: List[Dict[str, object]], k: int = 5) -> str:
    tipos = clasificar_columnas(filas)
    directos = [c for c, t in tipos.items() if t == "directo"]
    cuasi = [c for c, t in tipos.items() if t == "cuasi"]
    textos = [c for c, t in tipos.items() if t == "texto"]
    lineas = [f"{len(filas)} filas, {len(tipos)} columnas", ""]
    lineas.append("Datos personales directos (sacar o reemplazar por código): " + (", ".join(directos) or "ninguno"))
    lineas.append("Cuasi identificadores (revisar si se publican juntos): " + (", ".join(cuasi) or "ninguno"))
    lineas.append("Texto libre (limpiar antes de analizar): " + (", ".join(textos) or "ninguno"))
    chicos = grupos_pequenos(filas, cuasi, k)
    if chicos:
        lineas.append("")
        lineas.append(f"{len(chicos)} combinaciones de {', '.join(cuasi)} tienen menos de {k} personas. "
                      "No publiques resultados de esos grupos por separado.")
    return "\n".join(lineas)
