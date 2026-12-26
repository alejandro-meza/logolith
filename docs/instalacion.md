# Instalación

Requiere Python 3.10 o posterior. Hay dos casos: usar logolith en otros proyectos o
trabajar sobre su código.

## Usar logolith

`pipx` y `uv tool` instalan el comando en `~/.local/bin`, con sus dependencias aisladas
de la Python del sistema.

```bash
pipx install git+https://github.com/alejandro-meza/logolith.git
```

```bash
uv tool install git+https://github.com/alejandro-meza/logolith.git
```

Para actualizar, agregar `--force` al comando de `pipx` o `--reinstall` al de `uv`.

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
