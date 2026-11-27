# seudoanónimo

**Analiza encuestas sin exponer a las personas que respondieron.**

Cada persona pasa a ser un código. La llave que une código y persona queda en un archivo aparte, que no compartes. Así puedes analizar las respuestas, compartirlas con tu equipo o pasárselas a un modelo de IA sin que nadie vea quién dijo qué.

**Úsalo en el navegador:** https://davidlealo.github.io/seudoanonimo/
Todo ocurre en tu computador: el archivo no se sube a ningún servidor.

Hecho por [ONG Innovacien](https://www.innovacien.org). Licencia Apache-2.0.

## Qué hace

| Paso | Qué pasa |
| --- | --- |
| **Revisar** | Avisa qué columnas parecen datos personales (RUT, correo, teléfono, nombre), cuáles son cuasi identificadores (comuna, cargo, edad) y qué grupos tienen tan pocas personas que alguien podría reconocerlas. |
| **Seudonimizar** | Reemplaza a cada persona por un código estable (`P-3F9A1C02`), calculado con HMAC-SHA256 y una clave secreta. Con la misma clave, la misma persona recibe siempre el mismo código, así puedes cruzar una encuesta de entrada con una de salida. Guarda la llave aparte. |
| **Anonimizar** | Igual, pero con códigos al azar y sin llave: nadie puede volver a la persona. |
| **Limpiar texto libre** | Tapa correos, RUT, teléfonos y los nombres de las personas del propio archivo en las respuestas abiertas. |
| **Preguntar a una IA** (opcional) | Envía el archivo ya anonimizado a un modelo de IA con tu propia API key. Antes de enviar revisa que no queden RUT ni correos; si encuentra alguno, no envía nada. |

## Seudonimizar no es anonimizar

La Ley 21.719 distingue las dos cosas:

- **Seudonimizar** (art. 2 letra l): los datos ya no se pueden atribuir a una persona sin información adicional que se guarda aparte. **Siguen siendo datos personales**, y la ley los sigue protegiendo.
- **Anonimizar** (art. 2 letra k): es irreversible. Un dato anonimizado deja de ser dato personal.

Por eso la herramienta se llama *seudo*anónimo: el modo por defecto seudonimiza, y lo dice así. Ojo: aunque saques nombres y RUT, una combinación como comuna más cargo puede identificar a alguien. La revisión de riesgo te avisa cuando un grupo tiene menos de 5 personas.

Más detalle en la [guía breve de la Ley 21.719 para quienes hacen encuestas](guia/LEY_21719.md).

## En el navegador

1. Abre https://davidlealo.github.io/seudoanonimo/
2. Elige tu archivo (Excel o CSV).
3. Revisa las columnas: cuál identifica a la persona, cuáles se sacan y cuáles son texto libre.
4. Elige seudonimizar o anonimizar y descarga `anonimo.csv`. Si seudonimizaste, guarda `PRIVADO_llave.csv` y `PRIVADO_clave.txt` en un lugar seguro.

Para la próxima encuesta, usa la opción «Usar mi clave anterior» y las mismas personas tendrán los mismos códigos.

## En la línea de comandos

```bash
git clone https://github.com/davidlealo/seudoanonimo.git
cd seudoanonimo
python3 -m venv .venv && .venv/bin/pip install -e .

# Revisar
.venv/bin/seudoanonimo revisar --entrada ejemplos/encuesta_ficticia.csv

# Seudonimizar (la salida va a una carpeta privada, nunca dentro del repositorio)
.venv/bin/seudoanonimo seudonimizar --entrada ejemplos/encuesta_ficticia.csv \
    --id "RUT" --quitar "Nombre completo,Correo,Teléfono" --texto "Comentarios" \
    --salida ~/privado/encuesta1

# Anonimizar
.venv/bin/seudoanonimo anonimizar --entrada ejemplos/encuesta_ficticia.csv \
    --id "RUT" --quitar "Nombre completo,Correo,Teléfono" --salida ~/privado/encuesta1

# Preguntar a una IA (opcional, con tu propia key)
ANTHROPIC_API_KEY=... .venv/bin/seudoanonimo preguntar \
    --datos ~/privado/encuesta1/anonimo.csv --prompt "Agrupa los comentarios por tema"
```

La página web y la línea de comandos usan las mismas reglas: con la misma clave dan los mismos códigos. Hay una prueba automática que lo verifica.

## Reglas de la casa

- **Este repositorio nunca guarda datos de personas.** El `.gitignore` excluye planillas y archivos `PRIVADO_*`, y la línea de comandos se niega a escribir dentro del repositorio. Los ejemplos son inventados.
- **La llave y la clave no se comparten** ni se envían a ningún modelo de IA.
- **La IA solo resume o redacta.** Las decisiones sobre personas (por ejemplo, a qué curso va cada una) se toman con reglas escritas que se pueden auditar.

## Pruebas

```bash
.venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

## Contribuir

¿Encontraste un caso que no se limpia bien, o un dato personal que la revisión no detecta? Abre un *issue* con un ejemplo **inventado**. Nunca pegues datos reales.

## English

*seudoanónimo* pseudonymizes or anonymizes survey responses locally, in your browser or on the command line, before analysis or before sending them to an AI model. Personal identifiers are replaced by HMAC-SHA256 codes; the re-identification key stays in a separate file. Built by ONG Innovacien (Chile) with the Chilean data protection law (Ley 21.719) in mind. Apache-2.0.

---

Esta herramienta ayuda a proteger datos personales, pero no es asesoría legal.
