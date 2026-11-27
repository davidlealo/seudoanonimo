"""Paso opcional: preguntarle a un modelo de IA sobre datos YA anonimizados.

Cada organización usa su propia API key (variable de entorno). Antes de enviar,
se revisa que el archivo no traiga RUT ni correos; si los trae, no se envía nada.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

_RUT = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b")
_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


class DatosPersonalesDetectados(ValueError):
    pass


def verificar_anonimo(texto: str) -> None:
    hallazgos = len(_RUT.findall(texto)) + len(_CORREO.findall(texto))
    if hallazgos:
        raise DatosPersonalesDetectados(
            f"El archivo trae {hallazgos} RUT o correos. Anonimízalo antes de enviarlo a un modelo de IA.")


def preguntar(datos_csv: str, prompt: str, proveedor: str = "anthropic", modelo: str | None = None,
              max_tokens: int = 4000) -> str:
    verificar_anonimo(datos_csv)
    sistema = ("Analizas resultados de encuestas que ya fueron anonimizadas: cada fila es un código, no una "
               "persona identificable. No intentes reidentificar a nadie. Responde en español, con cifras "
               "tomadas de los datos y sin inventar.")
    contenido = f"{prompt}\n\n<datos formato=\"csv\">\n{datos_csv}\n</datos>"
    if proveedor == "anthropic":
        clave = os.environ["ANTHROPIC_API_KEY"]
        cuerpo = {"model": modelo or os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5"), "max_tokens": max_tokens,
                  "system": sistema, "messages": [{"role": "user", "content": contenido}]}
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(cuerpo).encode(),
                                     headers={"x-api-key": clave, "anthropic-version": "2023-06-01",
                                              "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            return "".join(b.get("text", "") for b in json.load(r)["content"])
    if proveedor == "openai":  # también sirve para endpoints compatibles (Azure, locales)
        base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        cuerpo = {"model": modelo or os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), "max_tokens": max_tokens,
                  "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": contenido}]}
        req = urllib.request.Request(f"{base}/chat/completions", data=json.dumps(cuerpo).encode(),
                                     headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                                              "content-type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            return json.load(r)["choices"][0]["message"]["content"]
    raise ValueError(f"Proveedor desconocido: {proveedor}")
