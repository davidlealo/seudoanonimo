"""Seudonimización y limpieza de texto libre.

- `Seudonimizador`: convierte un identificador (RUT, correo) en un código estable
  con HMAC-SHA256 y una clave secreta. Con la misma clave, la misma persona recibe
  siempre el mismo código (permite cruzar diagnóstico, curso y prueba posterior);
  sin la clave, el código no se puede revertir.
- `limpiar_texto`: tapa correos, RUT, teléfonos y nombres conocidos en respuestas
  abiertas antes de que salgan hacia el análisis o hacia un modelo de IA.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import unicodedata
from pathlib import Path
from typing import Iterable, Set

_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_RUT = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}\s*-\s*[\dkK]\b")
_TELEFONO = re.compile(r"(?:\+?56\s?)?(?:9\s?)?\d{4}\s?\d{4}\b")


def normalizar_rut(valor: object) -> str:
    """'12.345.678-k' -> '12345678K'. Sirve también para otros identificadores."""
    t = re.sub(r"[^0-9kK]", "", str(valor or "")).upper()
    return t or str(valor or "").strip().lower()


def nueva_clave() -> str:
    return secrets.token_hex(32)


def cargar_o_crear_clave(ruta: Path) -> str:
    """La clave vive junto a la llave de reidentificación, nunca en el repositorio."""
    if ruta.exists():
        return ruta.read_text().strip()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    clave = nueva_clave()
    ruta.write_text(clave + "\n")
    try:
        ruta.chmod(0o600)
    except OSError:
        pass
    return clave


class Seudonimizador:
    def __init__(self, clave: str, prefijo: str = "P", largo: int = 8):
        if len(clave) < 32:
            raise ValueError("La clave debe tener al menos 32 caracteres")
        self._clave = clave.encode()
        self.prefijo = prefijo
        self.largo = largo

    def codigo(self, identificador: object) -> str:
        mac = hmac.new(self._clave, normalizar_rut(identificador).encode(), hashlib.sha256)
        return f"{self.prefijo}-{mac.hexdigest()[: self.largo].upper()}"


def _sin_tildes(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def tokens_de_nombres(nombres: Iterable[object], minimo: int = 4) -> Set[str]:
    """Palabras de los nombres de las personas del archivo (para taparlas en texto libre)."""
    comunes = {"de", "del", "la", "las", "los", "y", "san", "santa"}
    out: Set[str] = set()
    for n in nombres:
        for p in re.split(r"[\s,]+", _sin_tildes(str(n or "")).lower()):
            if len(p) >= minimo and p not in comunes:
                out.add(p)
    return out


def limpiar_texto(texto: object, nombres: Set[str] | None = None) -> str:
    """Tapa datos personales. Conservador: prefiere tapar de más que de menos."""
    if texto is None:
        return ""
    t = str(texto)
    t = _CORREO.sub("[correo]", t)
    t = _RUT.sub("[rut]", t)
    t = _TELEFONO.sub("[teléfono]", t)
    if nombres:
        def tapar(m: re.Match) -> str:
            return "[nombre]" if _sin_tildes(m.group(0)).lower() in nombres else m.group(0)
        t = re.sub(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]{4,}", tapar, t)
    return t.strip()
