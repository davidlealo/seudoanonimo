"""seudoanonimo · analiza encuestas sin exponer a las personas.

  # 1) Revisar qué columnas parecen datos personales
  seudoanonimo revisar --entrada respuestas.xlsx

  # 2a) Seudonimizar: cada persona pasa a ser un código y la llave queda aparte
  seudoanonimo seudonimizar --entrada respuestas.xlsx --id "Correo" \\
      --quitar "Nombre,Teléfono" --texto "Comentarios" --salida ~/privado/encuesta1

  # 2b) Anonimizar: igual, pero sin llave (no se puede volver a la persona)
  seudoanonimo anonimizar --entrada respuestas.xlsx --id "Correo" --quitar "Nombre" --salida ~/privado/encuesta1

  # 3) Preguntarle a un modelo de IA sobre el resultado (opcional, con tu propia API key)
  ANTHROPIC_API_KEY=... seudoanonimo preguntar --datos ~/privado/encuesta1/anonimo.csv \\
      --prompt "Agrupa los comentarios por tema y cuenta cuántos hay de cada uno"
"""
from __future__ import annotations

import argparse
import csv
import secrets
import sys
from pathlib import Path

from seudoanonimo.lector import leer_tabla
from seudoanonimo.riesgo import informe
from seudoanonimo.seudonimo import Seudonimizador, cargar_o_crear_clave, limpiar_texto, tokens_de_nombres


def _lista(texto: str | None) -> list[str]:
    return [c.strip() for c in (texto or "").split(",") if c.strip()]


def _escribir(ruta: Path, filas: list[dict]) -> None:
    with open(ruta, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)


def _salida_segura(salida: Path) -> Path:
    salida = salida.expanduser().resolve()
    repo = Path(__file__).resolve().parent.parent
    if salida == repo or repo in salida.parents:
        sys.exit("La salida no puede quedar dentro del repositorio: elige una carpeta privada.")
    salida.mkdir(parents=True, exist_ok=True)
    return salida


def procesar(a, con_llave: bool) -> None:
    filas = leer_tabla(a.entrada, a.hoja)
    if not filas:
        sys.exit("El archivo no tiene filas.")
    faltan = [c for c in [a.id, *_lista(a.quitar), *_lista(a.texto)] if c not in filas[0]]
    if faltan:
        sys.exit(f"No encuentro estas columnas: {', '.join(faltan)}")
    salida = _salida_segura(a.salida)
    quitar, textos = _lista(a.quitar), _lista(a.texto)
    nombres = tokens_de_nombres(f.get(c) for f in filas for c in quitar)
    if con_llave:
        seud = Seudonimizador(cargar_o_crear_clave(salida / "PRIVADO_clave.txt"), prefijo=a.prefijo)
        codigo = seud.codigo
    else:  # código al azar por fila: no hay forma de volver a la persona
        usados: set[str] = set()

        def codigo(_):
            while (c := f"{a.prefijo}-{secrets.token_hex(4).upper()}") in usados:
                pass
            usados.add(c)
            return c
    anonimo, llave = [], []
    for f in filas:
        cod = codigo(f.get(a.id))
        if con_llave:
            llave.append({"código": cod, a.id: f.get(a.id), **{c: f.get(c) for c in quitar}})
        fila = {"código": cod}
        for k, v in f.items():
            if k == a.id or k in quitar:
                continue
            fila[k] = limpiar_texto(v, nombres) if k in textos else v
        anonimo.append(fila)
    _escribir(salida / "anonimo.csv", anonimo)
    if con_llave:
        _escribir(salida / "PRIVADO_llave.csv", llave)
        print(f"{len(anonimo)} filas · anonimo.csv para analizar · PRIVADO_llave.csv y PRIVADO_clave.txt no se comparten")
    else:
        print(f"{len(anonimo)} filas · anonimo.csv sin llave: no se puede volver a la persona")
    print()
    print(informe(anonimo))


def main() -> None:
    ap = argparse.ArgumentParser(prog="seudoanonimo", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    rv = sub.add_parser("revisar", help="avisa qué columnas parecen datos personales")
    rv.add_argument("--entrada", type=Path, required=True)
    rv.add_argument("--hoja")
    rv.set_defaults(fn=lambda a: print(informe(leer_tabla(a.entrada, a.hoja))))

    for nombre, con_llave, ayuda in (("seudonimizar", True, "código estable + llave aparte"),
                                     ("anonimizar", False, "código al azar, sin llave")):
        p = sub.add_parser(nombre, help=ayuda)
        p.add_argument("--entrada", type=Path, required=True)
        p.add_argument("--hoja")
        p.add_argument("--id", required=True, help="columna que identifica a la persona (RUT, correo)")
        p.add_argument("--quitar", help="otras columnas con datos personales, separadas por coma")
        p.add_argument("--texto", help="columnas de texto libre a limpiar, separadas por coma")
        p.add_argument("--prefijo", default="P")
        p.add_argument("--salida", type=Path, required=True)
        p.set_defaults(fn=lambda a, cl=con_llave: procesar(a, cl))

    pr = sub.add_parser("preguntar", help="consulta a un modelo de IA sobre datos ya anonimizados")
    pr.add_argument("--datos", type=Path, required=True)
    pr.add_argument("--prompt", required=True)
    pr.add_argument("--proveedor", default="anthropic", choices=["anthropic", "openai"])
    pr.add_argument("--modelo")

    def _preguntar(a):
        from seudoanonimo.ia import preguntar
        print(preguntar(a.datos.expanduser().read_text(encoding="utf-8"), a.prompt, a.proveedor, a.modelo))
    pr.set_defaults(fn=_preguntar)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
