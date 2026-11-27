"""Pruebas con datos inventados. Nunca uses datos reales en este repositorio."""
import csv
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from seudoanonimo.ia import DatosPersonalesDetectados, verificar_anonimo
from seudoanonimo.lector import leer_tabla
from seudoanonimo.riesgo import clasificar_columnas, grupos_pequenos
from seudoanonimo.seudonimo import Seudonimizador, limpiar_texto, normalizar_rut, tokens_de_nombres

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLO = RAIZ / "ejemplos" / "encuesta_ficticia.csv"
CLAVE = "x" * 64


def test_mismo_rut_mismo_codigo_en_cualquier_formato():
    s = Seudonimizador(CLAVE, "P")
    assert s.codigo("12.345.678-k") == s.codigo("12345678K") == s.codigo(" 12345678-k ")
    assert s.codigo("12345678-k") != s.codigo("12345679-k")
    assert Seudonimizador("y" * 64, "P").codigo("12345678-k") != s.codigo("12345678-k")


def test_clave_corta_se_rechaza():
    with pytest.raises(ValueError):
        Seudonimizador("corta")


def test_normalizar_rut_y_correo():
    assert normalizar_rut("9.876.543-2") == "98765432"
    assert normalizar_rut(" Ana@Ejemplo.cl ") == "ana@ejemplo.cl"


def test_limpiar_texto_tapa_datos_personales():
    nombres = tokens_de_nombres(["Juana Pérez Soto"])
    t = limpiar_texto("Hablar con Juana al +56 9 1234 5678 o juana@mail.cl, RUT 12.345.678-k", nombres)
    assert "Juana" not in t and "1234" not in t and "@" not in t and "12.345" not in t
    assert limpiar_texto("El taller fue muy útil", nombres) == "El taller fue muy útil"


def test_ia_se_niega_si_hay_datos_personales():
    with pytest.raises(DatosPersonalesDetectados):
        verificar_anonimo("código,correo\nP-1,ana@mail.cl")
    verificar_anonimo("código,tema\nP-1,taller")


def test_riesgo_detecta_columnas_del_ejemplo():
    tipos = clasificar_columnas(leer_tabla(EJEMPLO))
    for col in ("Nombre completo", "Correo", "RUT", "Teléfono"):
        assert tipos[col] == "directo"
    assert tipos["Comuna"] == "cuasi" and tipos["Cargo"] == "cuasi"
    assert tipos["Comentarios"] == "texto"


def test_grupos_pequenos():
    filas = [{"Comuna": "Maipú", "Cargo": "Directora"}] + [{"Comuna": "Maipú", "Cargo": "Docente"}] * 5
    assert grupos_pequenos(filas, ["Comuna", "Cargo"]) == {"Maipú · Directora": 1}


def _correr(*args):
    return subprocess.run([sys.executable, "-m", "seudoanonimo", *args], cwd=RAIZ, capture_output=True, text=True)


def test_cli_seudonimizar_de_punta_a_punta(tmp_path):
    r = _correr("seudonimizar", "--entrada", str(EJEMPLO), "--id", "RUT", "--quitar", "Nombre completo,Correo,Teléfono",
                "--texto", "Comentarios", "--salida", str(tmp_path))
    assert r.returncode == 0, r.stderr
    anonimo = (tmp_path / "anonimo.csv").read_text(encoding="utf-8")
    assert not re.search(r"@|\d{2}\.\d{3}\.\d{3}|Valentina|Matías|4444", anonimo)
    assert (tmp_path / "PRIVADO_llave.csv").exists() and (tmp_path / "PRIVADO_clave.txt").exists()
    # La misma clave da los mismos códigos la segunda vez
    primero = [f["código"] for f in csv.DictReader(open(tmp_path / "anonimo.csv", encoding="utf-8"))]
    _correr("seudonimizar", "--entrada", str(EJEMPLO), "--id", "RUT", "--salida", str(tmp_path))
    segundo = [f["código"] for f in csv.DictReader(open(tmp_path / "anonimo.csv", encoding="utf-8"))]
    assert primero == segundo


def test_cli_anonimizar_no_deja_llave(tmp_path):
    r = _correr("anonimizar", "--entrada", str(EJEMPLO), "--id", "RUT", "--quitar", "Nombre completo,Correo,Teléfono",
                "--salida", str(tmp_path))
    assert r.returncode == 0, r.stderr
    assert not (tmp_path / "PRIVADO_llave.csv").exists() and not (tmp_path / "PRIVADO_clave.txt").exists()


def test_cli_no_escribe_dentro_del_repo():
    r = _correr("anonimizar", "--entrada", str(EJEMPLO), "--id", "RUT", "--salida", str(RAIZ / "salida"))
    assert r.returncode != 0 and not (RAIZ / "salida").exists()


@pytest.mark.skipif(shutil.which("node") is None, reason="sin Node.js")
def test_paridad_con_la_version_del_navegador():
    """La página web y la línea de comandos dan exactamente los mismos códigos y la misma limpieza."""
    html = (RAIZ / "docs" / "index.html").read_text(encoding="utf-8")
    reglas = html.split("// ---------- Las mismas reglas")[1].split("\n", 1)[1].split("// ---------- Interfaz")[0]
    casos = ["12.345.678-k", "12345678K", " Ana@Ejemplo.cl ", "9.876.543-2"]
    texto = "Hablar con Juana al +56 9 1234 5678 o juana@mail.cl, RUT 12.345.678-k"
    js = reglas + f"""
    (async () => {{
      const cod = await crearSeudonimizador({json.dumps(CLAVE)}, "P");
      const codigos = [];
      for (const c of {json.dumps(casos)}) codigos.push(await cod(c));
      const limpio = limpiarTexto({json.dumps(texto)}, tokensDeNombres(["Juana Pérez Soto"]));
      console.log(JSON.stringify({{codigos, limpio}}));
    }})();
    """
    salida = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    s = Seudonimizador(CLAVE, "P")
    assert salida["codigos"] == [s.codigo(c) for c in casos]
    assert salida["limpio"] == limpiar_texto(texto, tokens_de_nombres(["Juana Pérez Soto"]))
