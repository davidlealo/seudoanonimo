"""Verificador de los ejercicios del curso «Encuestas que cuidan a las personas».

Cada función revisa un ejercicio de un Colab, dice qué está bien, qué falta y da
una pista, y devuelve True si todo está bien. Calcula las respuestas desde los
datos inventados de curso/datos-ficticios, así que no hay que creerle a nadie:
puedes leer este archivo y ver qué revisa.

Algunas revisiones de texto (la invitación, el issue, el pull request) buscan
palabras. Sirven de guía, no reemplazan tu criterio.
"""
from __future__ import annotations

import csv
import importlib
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATOS = REPO / "curso" / "datos-ficticios"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

_RUT = re.compile(r"\b\d{1,2}\.?\d{3}\.?\d{3}\s*-\s*[\dkK]\b")
_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_TELEFONO = re.compile(r"(?:\+?56\s?)?9\s?\d{4}\s?\d{4}\b")


# ------------------------------------------------------------------ ayudas

def _n(t: object) -> str:
    t = unicodedata.normalize("NFD", str(t or "")).lower().strip()
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _leer(nombre: str) -> list[dict]:
    with open(DATOS / nombre, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class _Informe:
    def __init__(self, titulo: str):
        self.titulo, self.ok, self.lineas = titulo, True, []

    def bien(self, texto: str) -> None:
        self.lineas.append(f"  ✅ {texto}")

    def mal(self, texto: str, pista: str = "") -> None:
        self.ok = False
        self.lineas.append(f"  ❌ {texto}" + (f"\n     Pista: {pista}" if pista else ""))

    def nota(self, texto: str) -> None:
        self.lineas.append(f"  💡 {texto}")

    def revisar(self, condicion: bool, bien: str, mal: str, pista: str = "") -> bool:
        (self.bien(bien) if condicion else self.mal(mal, pista))
        return condicion

    def cerrar(self, felicitacion: str = "") -> bool:
        print(self.titulo)
        print("\n".join(self.lineas))
        if self.ok:
            print("\n🎉 ¡Listo! " + felicitacion if felicitacion else "\n🎉 ¡Listo!")
        else:
            print("\nCorrige lo marcado con ❌ y vuelve a ejecutar la celda.")
        return self.ok


def _vacio(respuesta: object, inf: _Informe) -> bool:
    if respuesta is None or respuesta is ... or respuesta == "" or respuesta == [] or respuesta == {}:
        inf.mal("Todavía no completas tu respuesta.", "Reemplaza el None (o los ...) de la celda «Tu turno».")
        return True
    return False


def _conjunto(lista) -> set[str]:
    return {_n(x) for x in (lista or [])}


def _comparar_conjuntos(inf: _Informe, dada, esperada: set[str], nombre: str, pistas: dict | None = None) -> None:
    dada = _conjunto(dada)
    faltan, sobran = esperada - dada, dada - esperada
    if not faltan and not sobran:
        inf.bien(f"{nombre}: correcto.")
        return
    for f in sorted(faltan):
        inf.mal(f"{nombre}: falta «{f}».", (pistas or {}).get(f, ""))
    for s in sorted(sobran):
        inf.mal(f"{nombre}: «{s}» no va aquí.", (pistas or {}).get(s, ""))


def _veredictos(inf: _Informe, dada: dict, esperada: dict, explicaciones: dict) -> None:
    dada = {_n(k): v for k, v in (dada or {}).items()}
    for clave, correcto in esperada.items():
        valor = dada.get(_n(clave))
        if isinstance(valor, str):
            valor = _n(valor)
        if valor is None:
            inf.mal(f"«{clave}»: sin respuesta.")
        elif valor == correcto:
            inf.bien(f"«{clave}»")
        else:
            inf.mal(f"«{clave}»", explicaciones.get(clave, ""))


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True).stdout.strip()


# ======================================================== MÓDULO 1

def m1_01(directos, indirectos) -> bool:
    """Qué columnas de la encuesta de entrada de la fundación son datos personales."""
    inf = _Informe("Ejercicio: ¿qué sabe esta encuesta de las personas?")
    if _vacio(directos, inf) or _vacio(indirectos, inf):
        return inf.cerrar()
    _comparar_conjuntos(inf, directos, {"nombre completo", "rut", "correo", "telefono"}, "Directos", {
        "edad": "La edad sola no dice quién es: es un dato indirecto.",
        "comuna": "La comuna sola no dice quién es: es un dato indirecto."})
    texto = _n("¿Qué es lo que más te cuesta al buscar trabajo?")
    dada = _conjunto(indirectos) - {texto}
    _comparar_conjuntos(inf, dada, {"edad", "comuna"}, "Indirectos", {
        "marca temporal": "La hora de respuesta casi nunca identifica sola. Puede hacerlo si se cruza con "
                          "quién estaba conectado a esa hora, pero aquí no la contamos.",
        "¿tienes trabajo hoy?": "Es información SOBRE la persona, pero no sirve para reconocerla.",
    })
    if texto in _conjunto(indirectos) or texto in _conjunto(directos):
        inf.nota("Bien visto: la respuesta abierta trae un correo y un teléfono en dos filas.")
    else:
        inf.nota("Mira las filas 3 y 11 de la respuesta abierta: alguien escribió su correo y otra persona su teléfono.")
    inf.nota("Mientras la fila tenga el RUT, TODA la fila es dato personal, incluida la confianza.")
    return inf.cerrar("Casi todo en una planilla de respuestas es dato personal.")


def _grupos_distribuidora() -> Counter:
    return Counter((f["Sucursal"], f["Cargo"]) for f in _leer("distribuidora_clima.csv"))


def m1_02_grupos(grupos_chicos) -> bool:
    inf = _Informe("Ejercicio: grupos de menos de 5 personas")
    if _vacio(grupos_chicos, inf):
        return inf.cerrar()
    esperado = {(s, c) for (s, c), n in _grupos_distribuidora().items() if n < 5}
    dado = {(str(s), str(c)) for s, c in grupos_chicos}
    for g in sorted(esperado - dado):
        inf.mal(f"Falta {g[0]} · {g[1]}.", "Revisa la tabla de conteos: cualquier número menor que 5 cuenta.")
    for g in sorted(dado - esperado):
        inf.mal(f"{g[0]} · {g[1]} tiene 5 o más personas.")
    if esperado == dado:
        inf.bien(f"Encontraste los {len(esperado)} grupos chicos.")
    return inf.cerrar("Cualquier persona de Coronel puede adivinar quién es el único jefe.")


def m1_02_cortes(cortes: dict) -> bool:
    inf = _Informe("Ejercicio: ¿qué cortes del informe se pueden publicar?")
    if _vacio(cortes, inf):
        return inf.cerrar()
    filas = _leer("distribuidora_clima.csv")
    def minimo(f):
        return min(Counter(f(x) for x in filas).values())
    esperada = {
        "por sucursal": minimo(lambda x: x["Sucursal"]) >= 5,
        "por cargo": minimo(lambda x: x["Cargo"]) >= 5,
        "por sucursal y cargo": minimo(lambda x: (x["Sucursal"], x["Cargo"])) >= 5,
        "Concepción / otras sucursales": minimo(
            lambda x: "Concepción" if x["Sucursal"] == "Concepción" else "Otras") >= 5,
    }
    _veredictos(inf, cortes, esperada, {
        "por sucursal": "Cuenta cuántas personas hay en Coronel.",
        "por cargo": "Ningún cargo tiene menos de 5 personas si juntas las tres sucursales.",
        "por sucursal y cargo": "Hay cinco combinaciones con menos de 5 personas.",
        "Concepción / otras sucursales": "Talcahuano y Coronel juntas suman 30 personas.",
    })
    return inf.cerrar("Juntar sucursales o mostrar un solo corte protege sin perder el informe.")


def m1_03(situaciones: dict, siguen_siendo_personales) -> bool:
    inf = _Informe("Ejercicio: ¿seudonimizar o anonimizar?")
    if _vacio(situaciones, inf):
        return inf.cerrar()
    esperada = {
        "Comparar la encuesta de entrada y la de salida de cada joven": "seudonimizar",
        "Publicar los resultados del taller en la página del centro comunitario": "anonimizar",
        "Mandar los comentarios a un servicio de IA para agruparlos por tema": "anonimizar",
        "Llamar a quienes dijeron que no tienen cómo moverse, para ofrecerles pasajes": "seudonimizar",
        "Entregar al municipio la base de datos para su informe anual": "anonimizar",
        "Seguir a los mismos docentes durante tres años": "seudonimizar",
    }
    _veredictos(inf, situaciones, esperada, {
        "Comparar la encuesta de entrada y la de salida de cada joven":
            "Para unir las dos encuestas, la misma persona necesita el mismo código.",
        "Llamar a quienes dijeron que no tienen cómo moverse, para ofrecerles pasajes":
            "Para llamar a alguien tienes que poder volver a la persona: eso necesita la llave.",
        "Seguir a los mismos docentes durante tres años": "Seguir en el tiempo pide códigos estables.",
        "Publicar los resultados del taller en la página del centro comunitario":
            "Lo que se publica no debería poder volver a nadie.",
        "Mandar los comentarios a un servicio de IA para agruparlos por tema":
            "A la IA solo le llega lo anonimizado: la IA no necesita saber quién es quién.",
        "Entregar al municipio la base de datos para su informe anual":
            "El municipio necesita los resultados, no a las personas.",
    })
    inf.revisar(siguen_siendo_personales is True,
                "Con la llave guardada, los datos siguen siendo personales.",
                "Si guardas la llave, ¿se puede volver a la persona?",
                "La ley dice que los datos seudonimizados siguen siendo datos personales.")
    return inf.cerrar()


def m1_04(afirmaciones: dict) -> bool:
    inf = _Informe("Ejercicio: lo que la Ley 21.719 pide (verdadero o falso)")
    if _vacio(afirmaciones, inf):
        return inf.cerrar()
    esperada = {
        "La ley prohíbe hacer encuestas que pidan el RUT": False,
        "Un archivo seudonimizado sigue siendo dato personal": True,
        "Si una consultora procesa la encuesta de tu organización, necesita un contrato con ella": True,
        "Mandar datos personales a un servicio de IA en otro país es una transferencia internacional": True,
        "Un archivo bien anonimizado deja de ser dato personal": True,
        "Basta con borrar la columna del nombre para que la encuesta sea anónima": False,
        "Si se filtra la llave, hay que tratarlo como una filtración de datos personales": True,
    }
    _veredictos(inf, afirmaciones, esperada, {
        "La ley prohíbe hacer encuestas que pidan el RUT":
            "La ley pide que el dato sea necesario y se proteja, no prohíbe pedirlo.",
        "Basta con borrar la columna del nombre para que la encuesta sea anónima":
            "Quedan el RUT, el correo y los cuasi identificadores como comuna y cargo.",
    })
    inf.nota("Esto no es asesoría legal. El detalle está en guia/LEY_21719.md del repositorio.")
    return inf.cerrar()


def m1_05(invitacion: str) -> bool:
    inf = _Informe("Ejercicio: la invitación honesta")
    if _vacio(invitacion, inf):
        return inf.cerrar()
    t = _n(invitacion)
    if "anonim" in t and not re.search(r"no (es |sera )?anonim", t):
        inf.mal("La invitación promete anonimato.",
                "Si la encuesta pide el RUT, no es anónima: es confidencial. Di «confidencial» y explica.")
    else:
        inf.bien("No promete un anonimato que no puede cumplir.")
    inf.revisar("100%" not in t, "Sin promesas absolutas.", "Evita el «100%».", "Nada es 100% seguro: explica qué haces.")
    elementos = {
        "para qué se usan las respuestas": r"usar|usaremos|sirve|serviran|objetivo|finalidad|para mejorar|para saber|para decidir|queremos saber",
        "quién verá las respuestas": r"vera|veran|acceso|tendra|tendran|equipo|solo .* personas",
        "qué pasa con el RUT (código y llave)": r"codigo|llave|seudonim|separad|confidencial",
        "cuánto tiempo se guardan": r"mes|meses|ano|anos|dias|hasta|eliminar|eliminaremos|borrar|borraremos|guardar",
        "a quién escribir con dudas": r"escrib|contact|consult|pregunt|@",
    }
    for nombre, patron in elementos.items():
        inf.revisar(bool(re.search(patron, t)), f"Dice {nombre}.", f"No encuentro {nombre}.")
    inf.nota("Este verificador busca palabras. Léela en voz alta: ¿la entendería alguien de bodega?")
    return inf.cerrar("Una invitación honesta no espanta: explica.")


def tramos_esperados(edad: int) -> str:
    if edad < 18:
        return "Menor de 18"
    if edad < 30:
        return "18 a 29"
    if edad < 45:
        return "30 a 44"
    if edad < 60:
        return "45 a 59"
    return "60 o más"


def m1_06(decisiones: dict, tramo_edad) -> bool:
    inf = _Informe("Ejercicio: diseñar para pedir menos")
    if _vacio(decisiones, inf):
        return inf.cerrar()
    esperada = {
        "Nombre completo": {"eliminar"},
        "RUT": {"eliminar"},
        "Fecha de nacimiento": {"cambiar"},
        "Dirección": {"eliminar"},
        "Teléfono (para avisarte de nuevos talleres)": {"cambiar", "eliminar"},
        "Taller al que asististe": {"mantener"},
        "Nota al taller (1 a 7)": {"mantener"},
        "Comentarios": {"mantener"},
    }
    explicaciones = {
        "Nombre completo": "Para evaluar un taller no hace falta saber quién respondió.",
        "RUT": "El centro no va a cruzar esta encuesta con otra.",
        "Fecha de nacimiento": "Cámbiala por tramos de edad: alcanza para el análisis y no identifica.",
        "Dirección": "No se usa para evaluar el taller.",
        "Teléfono (para avisarte de nuevos talleres)":
            "Pídelo aparte y solo a quien quiera que le avisen, no amarrado a sus respuestas.",
        "Taller al que asististe": "Sin el taller no sabes qué evaluar.",
        "Nota al taller (1 a 7)": "Es el corazón de la encuesta.",
        "Comentarios": "Se mantiene, y se limpia antes de compartir.",
    }
    dada = {_n(k): _n(v) for k, v in decisiones.items()}
    for pregunta, validas in esperada.items():
        v = dada.get(_n(pregunta))
        if v is None:
            inf.mal(f"«{pregunta}»: sin decisión.")
        elif v in validas:
            inf.bien(f"«{pregunta}»: {v}.")
        else:
            inf.mal(f"«{pregunta}»: {v}.", explicaciones[pregunta])
    if tramo_edad is None:
        inf.mal("Falta la función tramo_edad.")
    else:
        try:
            errores = [e for e in (12, 17, 18, 29, 30, 44, 45, 59, 60, 83) if tramo_edad(e) != tramos_esperados(e)]
            inf.revisar(not errores, "tramo_edad funciona en todos los bordes.",
                        f"tramo_edad falla con estas edades: {errores}.",
                        "Revisa los bordes: 29 va en «18 a 29» y 30 en «30 a 44».")
        except Exception as e:  # noqa: BLE001
            inf.mal(f"tramo_edad lanzó un error: {e}")
    return inf.cerrar("El dato que no pides es el único que nunca se filtra.")


# ======================================================== MÓDULO 2

def m2_01(columnas_directas, salio_del_computador) -> bool:
    from seudoanonimo.riesgo import clasificar_columnas
    inf = _Informe("Ejercicio: qué marca la revisión de riesgo")
    if _vacio(columnas_directas, inf):
        return inf.cerrar()
    tipos = clasificar_columnas(_leer("centro_talleres.csv"))
    _comparar_conjuntos(inf, columnas_directas, {_n(c) for c, t in tipos.items() if t == "directo"},
                        "Columnas marcadas como dato directo")
    inf.revisar(salio_del_computador is False, "El archivo no sale de tu computador.",
                "En la página web, ¿a qué servidor se sube el archivo?",
                "A ninguno: todo se procesa en el navegador.")
    return inf.cerrar()


def m2_02(columna_id, cuasi, texto_libre) -> bool:
    from seudoanonimo.riesgo import clasificar_columnas
    inf = _Informe("Ejercicio: revisar el riesgo de la encuesta de clima")
    if _vacio(columna_id, inf):
        return inf.cerrar()
    inf.revisar(_n(columna_id) == "rut", "La columna que identifica es el RUT.",
                f"«{columna_id}» no identifica a cada persona.", "¿Qué columna es distinta para cada persona?")
    _comparar_conjuntos(inf, cuasi, {"sucursal", "cargo", "antiguedad"}, "Cuasi identificadores", {
        "antiguedad": "La herramienta no la marcó, pero «Más de 3 años» en Coronel puede ser una sola persona. "
                      "La herramienta avisa; tú decides."})
    _comparar_conjuntos(inf, texto_libre, {"comentarios"}, "Texto libre", {
        "comentarios": "Lee los comentarios: uno dice «como único jefe de la sucursal»."})
    tipos = clasificar_columnas(_leer("distribuidora_clima.csv"))
    if tipos.get("Antigüedad") != "cuasi":
        inf.nota("La revisión automática no marcó «Antigüedad». ¿Un buen issue para el módulo 3?")
    return inf.cerrar()


def _filas_csv(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _sin_datos_personales(inf: _Informe, ruta: Path, nombres_de: str | None = None) -> None:
    texto = ruta.read_text(encoding="utf-8")
    hallazgos = {"RUT": _RUT.findall(texto), "correos": _CORREO.findall(texto), "teléfonos": _TELEFONO.findall(texto)}
    for que, lista in hallazgos.items():
        inf.revisar(not lista, f"Sin {que}.", f"Quedan {len(lista)} {que} en {ruta.name}.",
                    "Revisa qué columnas sacaste y cuáles limpiaste como texto libre.")
    if nombres_de:
        apellidos = {f["Nombre completo"].split()[1] for f in _leer(nombres_de)}
        quedan = sorted(a for a in apellidos if a in texto)
        inf.revisar(not quedan, "Sin nombres.", f"Quedan apellidos en el archivo: {', '.join(quedan[:4])}…",
                    "Saca la columna «Nombre completo».")


def m2_03(carpeta_privada, donde_guardar_llave) -> bool:
    inf = _Informe("Ejercicio: seudonimizar la encuesta de entrada")
    if _vacio(carpeta_privada, inf):
        return inf.cerrar()
    carpeta = Path(carpeta_privada).expanduser().resolve()
    inf.revisar(REPO not in carpeta.parents and carpeta != REPO, "La salida quedó fuera del repositorio.",
                "La salida está dentro del repositorio.", "Usa una carpeta privada, como /content/privado/entrada.")
    anonimo = carpeta / "anonimo.csv"
    if not anonimo.exists():
        inf.mal(f"No encuentro {anonimo}.", "Ejecuta la celda que corre seudonimizar.")
        return inf.cerrar()
    filas = _filas_csv(anonimo)
    inf.revisar(len(filas) == 40, "Están las 40 respuestas.", f"Hay {len(filas)} filas, esperaba 40.")
    inf.revisar("código" in filas[0], "Cada fila tiene su código.", "Falta la columna «código».")
    _sin_datos_personales(inf, anonimo, "fundacion_entrada.csv")
    inf.revisar((carpeta / "PRIVADO_llave.csv").exists() and (carpeta / "PRIVADO_clave.txt").exists(),
                "Están la llave y la clave.", "Faltan PRIVADO_llave.csv o PRIVADO_clave.txt.",
                "Seudonimizar entrega tres archivos; anonimizar, uno solo.")
    inf.revisar(_n(donde_guardar_llave) == "b", "La llave va a un lugar con acceso para pocas personas.",
                "Ese no es buen lugar para la llave.",
                "Si la llave queda junto al análisis o viaja por correo, el código deja de proteger.")
    return inf.cerrar("Tu equipo puede analizar sin ver a nadie.")


def _confianza(fila: dict) -> int:
    return int(next(v for k, v in fila.items() if k.startswith("¿Cuánta confianza")))


def m2_04(carpeta_entrada, carpeta_salida, cuantos_con_par, cuantos_mejoraron) -> bool:
    inf = _Informe("Ejercicio: la segunda encuesta con la misma clave")
    if _vacio(carpeta_salida, inf):
        return inf.cerrar()
    e = Path(carpeta_entrada).expanduser() / "anonimo.csv"
    s = Path(carpeta_salida).expanduser() / "anonimo.csv"
    if not (e.exists() and s.exists()):
        inf.mal("Falta alguno de los dos anonimo.csv.", "Corre primero las celdas que seudonimizan.")
        return inf.cerrar()
    ent = {f["código"]: f for f in _filas_csv(e)}
    sal = {f["código"]: f for f in _filas_csv(s)}
    comunes = set(ent) & set(sal)
    inf.revisar(len(comunes) == 36, "Las 36 personas que respondieron la salida tienen el mismo código que en la entrada.",
                f"Solo {len(comunes)} códigos coinciden.",
                "¿Usaste la MISMA clave? Copia PRIVADO_clave.txt a la carpeta de la salida antes de procesar.")
    mejoraron = sum(_confianza(sal[c]) > _confianza(ent[c]) for c in comunes)
    inf.revisar(cuantos_con_par == len(comunes), f"Cuentas bien a las personas con las dos encuestas ({len(comunes)}).",
                f"Con las dos encuestas hay {len(comunes)}, no {cuantos_con_par}.")
    inf.revisar(cuantos_mejoraron == mejoraron, f"Calculaste bien: {mejoraron} jóvenes subieron su confianza.",
                f"Tu cuenta da {cuantos_mejoraron}.", "Compara la confianza de salida con la de entrada, código por código.")
    return inf.cerrar("Mediste el avance de cada joven sin ver un solo nombre.")


def m2_05(filas_que_aun_identifican) -> bool:
    inf = _Informe("Ejercicio: lo que la limpieza no ve")
    if _vacio(filas_que_aun_identifican, inf):
        return inf.cerrar()
    esperadas = {2: "un apodo («la tía Chela»)", 5: "una descripción de su casa («la vecina del pasaje 4»)",
                 8: "un cargo único («la monitora del taller de los martes»)",
                 14: "un cargo único («presidenta de la junta de vecinos»)",
                 17: "un niño con su edad"}
    dadas = {int(x) for x in filas_que_aun_identifican}
    for fila, que in esperadas.items():
        inf.revisar(fila in dadas, f"Fila {fila}: {que}.", f"Te falta la fila {fila}.", f"Tiene {que}.")
    for fila in sorted(dadas - set(esperadas)):
        inf.mal(f"La fila {fila} ya quedó limpia o no identifica a nadie.")
    return inf.cerrar("Por eso el texto libre se lee antes de publicar, o se publica resumido por tema.")


def m2_06(texto_para_ia: str, prompt: str, quien_decide) -> bool:
    from seudoanonimo.ia import DatosPersonalesDetectados, verificar_anonimo
    inf = _Informe("Ejercicio: pedirle ayuda a una IA sin exponer a nadie")
    if _vacio(texto_para_ia, inf):
        return inf.cerrar()
    try:
        verificar_anonimo(texto_para_ia)
        inf.bien("El texto pasa la revisión: no trae RUT ni correos.")
    except DatosPersonalesDetectados as e:
        inf.mal(str(e), "Usa el archivo anonimizado y limpio, no el original.")
    inf.revisar(not _TELEFONO.search(texto_para_ia), "Sin teléfonos.", "Queda un teléfono.")
    p = _n(prompt)
    inf.revisar(bool(re.search(r"tema|agrup|categor", p)), "El pedido dice qué hacer (agrupar por tema).",
                "El pedido no dice qué quieres.", "Por ejemplo: «agrupa los comentarios en 4 a 6 temas».")
    inf.revisar(bool(re.search(r"sin nombre|no (incluyas|uses|pongas|menciones) nombre|sin identificar", p)),
                "Pide ejemplos sin nombres.", "Pide que cite ejemplos sin nombres.")
    inf.revisar("llave" not in p and "clave" not in p, "No manda la llave ni la clave.", "El pedido menciona la llave o la clave.")
    inf.revisar(_n(quien_decide) == "b", "Las decisiones sobre personas se toman con reglas escritas.",
                "¿Quién debería decidir sobre una persona?", "La IA resume; una regla escrita, que se puede revisar, decide.")
    return inf.cerrar()


# ======================================================== MÓDULO 3

def m3_01(autor_primer_commit, guardaria_xlsx) -> bool:
    inf = _Informe("Ejercicio: la historia del proyecto")
    if _vacio(autor_primer_commit, inf):
        return inf.cerrar()
    autor = _git("log", "--reverse", "--format=%an").splitlines()[0]
    inf.revisar(_n(autor_primer_commit) == _n(autor), f"El primer commit es de {autor}.",
                f"El primer commit no es de «{autor_primer_commit}».", "Mira la última línea de git log, o usa --reverse.")
    ignorado = subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q", "encuesta.xlsx"]).returncode == 0
    inf.revisar(guardaria_xlsx is (not ignorado), "Git nunca guardaría una planilla .xlsx en este repositorio.",
                "Revisa el .gitignore.", "La primera regla dice *.xlsx.")
    return inf.cerrar()


def m3_02(licencia, carpeta_pruebas, carpeta_web, cuantas_pruebas) -> bool:
    inf = _Informe("Ejercicio: leer un repositorio")
    if _vacio(licencia, inf):
        return inf.cerrar()
    inf.revisar("apache" in _n(licencia), "Licencia Apache-2.0.", "Esa no es la licencia.", "Abre el archivo LICENSE.")
    inf.revisar(_n(carpeta_pruebas).strip("/") == "tests", "Las pruebas están en tests/.", "Esa no es la carpeta de pruebas.")
    inf.revisar(_n(carpeta_web).strip("/") == "docs", "La página web está en docs/.",
                "Esa no es la carpeta de la página.", "GitHub Pages publica desde la carpeta docs/.")
    r = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", str(REPO / "tests")],
                       capture_output=True, text=True, cwd=REPO)
    m = re.search(r"(\d+) tests? collected", r.stdout)
    total = int(m.group(1)) if m else len(re.findall(r"::", r.stdout))
    inf.revisar(cuantas_pruebas == total, f"Hay {total} pruebas automáticas.", f"No son {cuantas_pruebas}.",
                "Corre la celda de pytest --collect-only y cuenta.")
    return inf.cerrar()


def m3_03(titulo: str, cuerpo: str) -> bool:
    inf = _Informe("Ejercicio: un issue útil")
    if _vacio(titulo, inf) or _vacio(cuerpo, inf):
        return inf.cerrar()
    t = _n(titulo)
    inf.revisar(15 <= len(titulo) <= 90, "El título tiene un largo razonable.", "El título es muy corto o muy largo.",
                "Entre 15 y 90 caracteres: que se entienda sin abrir el issue.")
    inf.revisar(not re.fullmatch(r"(error|bug|ayuda|problema|no funciona)[ .!]*", t), "El título dice algo concreto.",
                "El título es genérico.", "Ejemplo: «La revisión no marca la columna Matrícula como dato personal».")
    c = _n(cuerpo)
    for seccion in ("que esperaba", "que paso", "ejemplo"):
        inf.revisar(seccion in c, f"Tiene la sección «{seccion}».", f"Falta la sección «{seccion}».")
    inf.revisar("matricula" in c, "El ejemplo muestra la columna del problema.", "El ejemplo no muestra la columna Matrícula.")
    reales = [x for x in _CORREO.findall(cuerpo) if not x.endswith("@ejemplo.cl")]
    inf.revisar(not _RUT.findall(cuerpo) and not reales and not _TELEFONO.findall(cuerpo),
                "No trae RUT, teléfonos ni correos reales.",
                "El issue trae algo que parece un dato real.", "Un issue público lo ve cualquiera. Inventa todo: Ana, @ejemplo.cl.")
    return inf.cerrar("Ese issue se puede resolver sin preguntarte nada más.")


def _recargar_riesgo():
    import seudoanonimo.riesgo as r
    return importlib.reload(r)


def m3_04() -> bool:
    inf = _Informe("Ejercicio: rama y commit")
    rama = _git("branch", "--show-current")
    inf.revisar(rama not in ("main", "master", ""), f"Trabajas en la rama «{rama}».", "Sigues en main.",
                "Crea una rama: git switch -c agrega-matricula")
    mensaje = _git("log", "-1", "--format=%s")
    inf.revisar(10 <= len(mensaje) <= 72, "El mensaje del commit tiene buen largo.",
                f"El mensaje «{mensaje}» es muy corto o muy largo.", "Una frase: qué cambió y por qué.")
    inf.revisar(_n(mensaje) not in ("cambios", "update", "arreglo", "fix", "commit"), "El mensaje explica el cambio.",
                "El mensaje no dice nada.", "Ejemplo: «Revisión de riesgo: la matrícula es un dato personal directo».")
    cambio = _git("show", "HEAD", "--format=")
    inf.revisar("seudoanonimo/riesgo.py" in cambio and "matricula" in _n(cambio),
                "El commit agrega «matricula» en riesgo.py.", "El commit no cambia riesgo.py.")
    inf.revisar("docs/index.html" in cambio, "También en la página web: las dos versiones siguen iguales.",
                "Falta el mismo cambio en docs/index.html.",
                "La página y la línea de comandos usan las mismas reglas. Si cambias una, cambia la otra.")
    tipos = _recargar_riesgo().clasificar_columnas([{"Matrícula": "2026-0042", "Curso": "3° medio"}])
    inf.revisar(tipos.get("Matrícula") == "directo", "Ahora la revisión marca «Matrícula» como dato directo.",
                "La revisión todavía no marca «Matrícula».")
    return inf.cerrar("Tu cambio está listo para proponerlo.")


def m3_05(descripcion_pr: str) -> bool:
    inf = _Informe("Ejercicio: el pull request")
    if _vacio(descripcion_pr, inf):
        return inf.cerrar()
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", str(REPO / "tests")], capture_output=True, text=True, cwd=REPO)
    inf.revisar(r.returncode == 0, "Las pruebas automáticas pasan.", "Hay pruebas que fallan.",
                "Lee el error de pytest: dice qué prueba y en qué línea.")
    d = _n(descripcion_pr)
    for seccion in ("que cambia", "por que", "como se probo"):
        inf.revisar(seccion in d, f"Tiene «{seccion}».", f"Falta «{seccion}».")
    inf.revisar(bool(re.search(r"#\d+", descripcion_pr)), "Enlaza el issue que resuelve.",
                "No enlaza el issue.", "Escribe «Cierra #<número del issue>»: GitHub lo cierra solo al fusionar.")
    return inf.cerrar("Quien revisa entiende tu cambio sin abrir el código.")


def m3_06(predicciones: dict, politica: str) -> bool:
    inf = _Informe("Ejercicio: lo que nunca va a un repositorio, y una página para tu organización")
    if _vacio(predicciones, inf):
        return inf.cerrar()
    archivos = ["respuestas_clima.xlsx", "PRIVADO_llave.csv", "respuestas.csv",
                "curso/datos-ficticios/fundacion_entrada.csv", "docs/index.html", "guia/politica-de-datos.md"]
    for a in archivos:
        ignorado = subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q", a]).returncode == 0
        dada = predicciones.get(a)
        inf.revisar(dada is ignorado, f"{a}: {'Git lo ignora' if ignorado else 'Git lo guarda'}.",
                    f"{a}: te equivocaste.",
                    "Lee el .gitignore de arriba abajo; una línea con ! hace una excepción."
                    if "datos-ficticios" in a else "")
    if _vacio(politica, inf):
        return inf.cerrar()
    p = _n(politica)
    for seccion in ("para que", "quien", "cuanto tiempo", "contacto"):
        inf.revisar(seccion in p, f"La página dice «{seccion}».", f"Falta «{seccion}».")
    inf.revisar(not _RUT.findall(politica) and not _TELEFONO.findall(politica), "Sin datos personales.",
                "La página trae un RUT o un teléfono.")
    return inf.cerrar("Ya sabes proteger una encuesta y contribuir a un proyecto abierto.")
