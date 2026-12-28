---
title: logolith
subtitle: Generador de logos ASCII para CLIs
author: Documentación técnica
date: 28/12/2026
lang: es-AR
---

Guía de instalación, uso asistido, automatización e integración de logos ASCII en herramientas de terminal.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Contenido

1. Instalación

2. Guía de uso

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Instalación

Requiere Python 3.10 o posterior. Hay dos casos: usar logolith en otros proyectos o
trabajar sobre su código.

## Usar logolith

`pipx` y `uv tool` instalan el comando en `~/.local/bin`, con sus dependencias aisladas
de la Python del sistema.

```bash
pipx install logolith
```

```bash
uv tool install logolith
```

Para actualizar: `pipx upgrade logolith` o `uv tool upgrade logolith`.

### Desde un clon

```bash
git clone https://github.com/alejandro-meza/logolith.git
cd logolith
./install.sh --pipx --no-editable
```

`--no-editable` copia el código, así que el comando no depende de que el clon siga
existiendo. Para actualizar, repetir el mismo comando después de un `git pull`; no hace
falta desinstalar antes.

## Trabajar sobre el código

```bash
./install.sh
. .venv/bin/activate
pytest
```

Crea `.venv` en el repositorio, con el paquete en modo editable y las herramientas de
desarrollo (`pytest` y `ruff`). Los cambios en el código se aplican sin reinstalar. El
comando también se puede usar sin activar el entorno: `.venv/bin/logolith`.

Al trabajar en un entorno virtual, no hace falta `--break-system-packages` en Debian,
Ubuntu y otros sistemas que protegen la Python global (PEP 668).

### Opciones de `install.sh`

| Opción | Función |
|---|---|
| `--pipx` | instala el comando en el PATH del usuario en vez de en `.venv` |
| `--no-editable` | copia el código en vez de apuntar al repositorio |
| `--no-dev` | omite `pytest` y `ruff` |
| `--venv-path RUTA` | usa otro directorio para el entorno virtual |
| `--check` | informa dónde está instalado logolith, sin instalar nada |

## Número de versión

La versión se deriva de los tags de git. Entre versiones publicadas tiene una forma como
`0.3.1.dev3+g1a2b3c4`, que identifica el commit exacto; un sufijo `.d` seguido de una fecha
indica que había cambios sin commitear.

Se calcula al instalar, no al ejecutar. Después de cambiar de commit hay que reinstalar
para que `logolith --version` muestre el número correcto.

## Ver qué hay instalado

logolith puede quedar instalado en cuatro lugares: `pipx`, `uv tool`, la Python del usuario
y el entorno del repositorio. Desde un clon, este comando los revisa sin modificar nada:

```bash
./install.sh --check
```

```text
Instalaciones de logolith:

  pipx (comando global)      0.3.0        ~/.local/share/pipx/venvs/logolith
                             copia propia
  entorno del repositorio    0.3.1.dev3   ./.venv
                             para trabajar sobre logolith

  En el PATH responde: ~/.local/bin/logolith

  Hay más de una instalación. Conviven sin romperse, pero el PATH
  elige una sola y puede no ser la que estás editando.
```

## Desinstalar

Con la misma herramienta que se usó para instalar:

```bash
pipx uninstall logolith
uv tool uninstall logolith
```

Desde un clon, `uninstall.sh` busca en los cuatro lugares, muestra lo que encuentra y pide
confirmación antes de borrar:

```bash
./uninstall.sh
```

| Opción | Función |
|---|---|
| `--check` | informa qué hay instalado, sin desinstalar |
| `--only TIPO` | actúa sobre una sola: `pipx`, `uv-tool`, `user-site` o `repo-venv` |
| `--yes`, `-y` | no pide confirmación |
| `--venv-path RUTA` | busca el entorno virtual en otro directorio |

Sin `--only`, actúa sobre **todas** las instalaciones que encuentre, aunque se indique
`--venv-path`. Combinado con `--yes` las borra sin preguntar: en scripts conviene acotar
con `--only`. Sin una terminal interactiva, se niega a seguir salvo que se use `--yes`.

Los logos ya exportados a otros proyectos no se tocan y siguen funcionando.

Si el shell todavía busca el comando después de desinstalarlo, `hash -r` limpia la ruta que
bash guardó en memoria.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Guía de uso

logolith separa la elección de un logo en cuatro decisiones: el texto, la fuente, los
colores y el modo de gradiente. Se pueden tomar con el asistente o con subcomandos; las dos
formas producen el mismo resultado.

## Con el asistente

`logolith` sin argumentos, en una terminal, abre una generación guiada con vista previa en
cada paso. Al final propone exportar a uno de los paquetes que encuentra en el repositorio
actual, también dentro de `src/`:

```text
<paquete>/logo/
├── logo.txt
├── __init__.py
└── README.md
```

La exportación pide confirmación y no acepta rutas fuera del repositorio.

- **Volver:** cada paso después del texto tiene «← Volver», que conserva lo ya elegido.
- **Cancelar:** Ctrl-C termina sin exportar nada.
- **Páginas del catálogo:** → y ← pasan a la página siguiente y a la anterior.
- **Opciones:** Ctrl+O, mientras se escribe el texto, abre el idioma de la interfaz y la
  [skill para agentes](#usar-logolith-desde-un-agente). Lo que se cambia ahí se aplica en el momento.

El asistente exporta solo a Python. Para otros lenguajes o para `--runtime` hay que usar
[`eject`](#exportar).

## Con comandos

Los subcomandos son deterministas y no hacen preguntas, así que sirven para scripts.

```bash
# 1. Qué colores usa ya el proyecto destino
logolith palette /ruta/al/proyecto

# 2. La hoja de muestras, numerada
logolith sheet "mi-cli" --project /ruta/al/proyecto --mode all --manifest variantes.json

# 3. Exportar la variante elegida
logolith eject --package mi_cli --manifest variantes.json --pick 7 \
    -o mi_cli/logo/__init__.py --resource-out mi_cli/logo/logo.txt \
    --readme-out mi_cli/logo/README.md
```

El manifiesto guarda todos los datos de cada variante. Por eso `--pick 7` alcanza para
reproducir la elección más adelante.

## Elegir la fuente

`sheet` compara por defecto tres fuentes recomendadas. Para ver el resto del catálogo:

```bash
logolith fonts "mi-cli" --preview                      # primera página, al ancho de la terminal
logolith fonts "mi-cli" --preview --top 20 --page 2    # fuentes 21 a 40
logolith fonts "mi-cli" --preview --tier media --ascii # solo ancho medio y ASCII puro
```

Las recomendadas (★) van primero y después el resto, de la más angosta a la más ancha. Solo
aparecen las fuentes que sirven como logo para ese texto: las que lo dibujan y entran en 80
columnas y 12 líneas. El asistente usa el mismo orden y la misma numeración.

`--tier` acepta `compacta`, `media`, `ancha` y `excesiva`, o sus nombres en inglés. Sin `--preview`, `fonts` muestra
una tabla con las medidas.

## Elegir los colores

logolith no trae una paleta propia: los colores son parte de la identidad del proyecto que
va a usar el logo. Hay cuatro formas de indicarlos, acumulables y repetibles:

| Opción | Origen |
|---|---|
| `--project RUTA` | los colores que el proyecto ya usa, ordenados por frecuencia |
| `--color "#2563eb"` | un color, del que se deriva una rampa de oscuro a claro |
| `--blend "#cc0000:#00aaaa"` | la mezcla de dos colores |
| `--palettes-file paletas.json` | paletas definidas a mano |

Formato de `--palettes-file`, con cada terna en orden oscuro, medio y claro:

```json
{
  "azul":  {"ramp": ["#000080", "#0000cc", "#5c8cff"], "note": "sin carga semántica"},
  "verde": {"ramp": ["#004d00", "#008000", "#3cff3c"], "note": "estado ok"}
}
```

El gradiente va de claro a oscuro; `--dark-to-light` lo invierte.

## Elegir el modo de gradiente

| Modo | Efecto |
|---|---|
| `zones` | tres bandas: izquierda, centro y derecha (por defecto) |
| `horizontal` | gradiente continuo a lo ancho |
| `vertical` | gradiente de arriba hacia abajo, un color por línea |
| `diagonal` | gradiente en diagonal |
| `noise` | un tono al azar de la rampa en cada carácter |

`--mode` se puede repetir, y `--mode all` incluye todos. `noise` usa `--seed` para que el
resultado sea siempre el mismo.

## Exportar

`eject` escribe el arte, el código que lo colorea y una guía de integración. El código y la
guía salen en inglés y mencionan a logolith en un comentario y en el texto. La CLI que usa
el logo nunca imprime esa mención.

### Python

Es el formato por defecto. El módulo generado define `render_logo()` y solo depende de
`rich`:

```python
from mi_cli.logo import render_logo

render_logo()
```

Incluye una copia del arte por si `logo.txt` falta en la instalación. Aun así, conviene
declarar `logo.txt` como dato del paquete.

### Bash

```bash
logolith eject "mi-cli" --format bash --colors '#2563eb,#0f766e' --font smblock \
    -o logo/logo.sh --resource-out logo/logo.txt --readme-out logo/README.md
```

`logo.sh` define `print_logo` y lee `logo.txt` de su propio directorio:

```bash
source "$script_dir/logo/logo.sh"
print_logo
```

- **Colores:** 24 bits si `COLORTERM` es `truecolor` o `24bit`; si no, la paleta de 256.
- **Sin color:** no imprime nada si la salida no es una terminal, si `NO_COLOR` no
  está vacío o si `TERM` es `dumb`.
- **Compatibilidad:** Bash 3.2 o posterior, también con `set -euo pipefail`.
- **Modos:** solo `vertical`, que es el que usa por defecto.

### Rust, JavaScript, TypeScript y Go

```bash
# Rust
logolith eject "mi-cli" --format rust --colors '#2563eb,#0f766e' --mode diagonal \
    -o src/logo/mod.rs --readme-out src/logo/README.md

# JavaScript, o TypeScript con --format typescript e index.ts
logolith eject "mi-cli" --format javascript --colors '#2563eb,#0f766e' --mode diagonal \
    -o src/logo/index.js --readme-out src/logo/README.md

# Go
logolith eject "mi-cli" --format go --colors '#2563eb,#0f766e' --mode diagonal \
    -o internal/logo/logo.go --readme-out internal/logo/README.md
```

Cada uno es un solo archivo que usa únicamente la biblioteca estándar y ya trae el arte con sus
colores:

| Lenguaje | Función | Datos | Versión mínima |
|---|---|---|---|
| Rust | `logo::print_logo()` | `logo::LINES` | Rust 1.70 |
| JavaScript y TypeScript | `printLogo()` | `lines` | Node 20, con módulos ES |
| Go | `logo.Print()` | `logo.Lines` | Go 1.21 |

- **Datos:** cada línea es una lista de tramos con su texto, su color de 24 bits y el más cercano
  de la paleta de 256. Sirven si la CLI dibuja su propia pantalla.
  El ancho del logo, en columnas de terminal, está en `WIDTH` (Rust), `width` (JavaScript y
  TypeScript) y `Width` (Go).
- **Colores:** 24 bits si `COLORTERM` es `truecolor` o `24bit`, o si `WT_SESSION` no está
  vacío, como en Windows Terminal; si no, la paleta de 256.
- **Sin color:** la función no imprime nada si la salida no es una terminal, si `NO_COLOR` no está
  vacío o si `TERM` es `dumb`. Si falta `TERM`, hace falta `WT_SESSION` o `TERM_PROGRAM`: la
  consola clásica de Windows no define ninguna, así que tampoco muestra el logo.
- **Modos:** todos.
- **Cambiar el logo:** hay que exportarlo de nuevo. El programa no lee `logo.txt`: `--resource-out`
  lo escribe solo como referencia.

### JSON

Para un lenguaje sin exportación propia, `--format json` entrega los mismos datos:

```bash
logolith eject "mi-cli" --format json --colors '#2563eb,#0f766e' -o logo.json
```

```json
{
  "version": 1,
  "generator": "https://github.com/alejandro-meza/logolith",
  "mode": "zones",
  "colors": ["#2563eb", "#0f766e"],
  "width": 31,
  "lines": [
    [{"text": "   ____ ___", "rgb": [37, 99, 235], "ansi256": 26}]
  ]
}
```

`version` solo aumenta si se quita un campo o cambia su significado. `--readme-out` escribe una
guía, en inglés, con las secuencias de escape y los casos en que no conviene imprimir nada.

### Python con fuente y modo intercambiables

Con `--runtime`, el logo elegido queda fijo como valor por defecto, y la CLI puede ofrecer
otras fuentes y modos si logolith está instalado:

```bash
logolith eject demo --package demo_cli --colors '#3cff3c,#008000' \
    --font smblock --mode vertical --runtime \
    -o demo_cli/logo/__init__.py --resource-out demo_cli/logo/logo.txt \
    --readme-out demo_cli/logo/README.md
```

```python
from demo_cli.logo import available_fonts, render_logo, runtime_available

render_logo()
render_logo(colors=["#ff0000", "#0000ff"])
if runtime_available():
    assert "standard" in available_fonts()
    render_logo(font="standard", mode="diagonal")
```

| Cambio | Requiere logolith |
|---|---|
| Ninguno, o solo la paleta | no |
| La fuente o el modo | sí |
| La seed, en modo `noise` | sí |

El proyecto destino lo declara como dependencia opcional:

```toml
[project.optional-dependencies]
logo = ["logolith>=0.3,<1"]
```

Si logolith falta o su versión es incompatible, se imprime el logo por defecto con la paleta
pedida y un `RuntimeWarning`. Si está disponible y la fuente o el modo no son válidos,
`render_logo()` produce un `ValueError` antes de imprimir.

## Usar logolith desde un agente

Un agente no ve los colores de la terminal, así que no puede elegir un logo. El manifiesto
divide el trabajo:

1. El agente arma el comando `sheet` con `--manifest`.
2. Una persona lo ejecuta en su terminal y responde un número.
3. El agente exporta esa variante con `eject --manifest … --pick`.

Si la salida de `sheet` no es una terminal, el comando lo avisa.

La skill `ascii-logo` le explica este flujo al agente. Se instala para el usuario, en todos
los proyectos, o para uno solo:

```bash
logolith skill install --user
logolith skill install --project --path /ruta/al/proyecto
logolith skill status
```

Se copia en `.claude/skills/`; con `--agent codex`, en `.codex/skills/`. Para actualizarla
después de actualizar logolith, repetir `install`. Si alguien editó la copia, `install` y
`remove` no la tocan salvo que se agregue `--force`. `logolith skill remove` la quita, con
las mismas opciones.

`resources/show_variants.py` ofrece la misma hoja de muestras desde un clon del repositorio.
Necesita las dependencias de logolith, pero no el comando instalado:

```bash
python3 resources/show_variants.py "mi-cli" --project /ruta/al/proyecto \
    --top 3 --manifest variantes.json
```

## Idioma de la interfaz

logolith habla inglés y español. Por defecto sigue el idioma del sistema, y usa inglés si no
lo tiene.

```bash
logolith language        # muestra el actual y de dónde sale
logolith language en     # lo guarda
```

La elección se guarda en `~/.config/logolith/config.toml`, o dentro de `XDG_CONFIG_HOME` si
está definida. `LOGOLITH_LANG=es` tiene prioridad sobre lo guardado, algo útil en scripts.

El idioma no cambia los comandos, las opciones ni los archivos exportados. Las notas de las
paletas que guarda un manifiesto sí salen en el idioma actual.

## API de Python

`logolith.runtime` es la API pública y estable:

| Nombre | Devuelve |
|---|---|
| `API_VERSION` | la versión del contrato, hoy `1` |
| `fonts()` | las fuentes disponibles |
| `modes()` | los modos de gradiente |
| `render(wordmark, *, font, colors, mode="zones", seed=0)` | el logo como `rich.text.Text`, sin imprimirlo |

`API_VERSION` solo aumenta ante un cambio incompatible. Una fuente que no puede dibujar el
texto pedido produce un `ValueError`.

## Por qué el resultado coincide con la muestra

Los modos de gradiente están definidos en un solo lugar, `logolith/colorize.py`.

- **Python:** `eject` copia el código fuente del modo elegido dentro del módulo generado.
- **Los demás formatos:** `eject` calcula los colores con ese mismo código y los escribe en el
  archivo.

Así no hay una segunda implementación que pueda dar otro resultado. Un test compara la
muestra con el módulo generado, carácter por carácter, en todos los modos.
