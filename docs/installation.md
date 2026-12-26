# Installation

Requires Python 3.10 or later. There are two cases: using logolith in other projects or
working on its code.

## Using logolith

`pipx` and `uv tool` install the command into `~/.local/bin`, with its dependencies
isolated from the system Python.

```bash
pipx install git+https://github.com/alejandro-meza/logolith.git
```

```bash
uv tool install git+https://github.com/alejandro-meza/logolith.git
```

To update, add `--force` to the `pipx` command or `--reinstall` to the `uv` command.

### From a clone

```bash
git clone https://github.com/alejandro-meza/logolith.git
cd logolith
./install.sh --pipx --no-editable
```

`--no-editable` copies the code, so the command does not depend on the clone continuing
to exist. To update, repeat the same command after a `git pull`; you do not need to
uninstall first.

## Working on the code

```bash
./install.sh
. .venv/bin/activate
pytest
```

Creates `.venv` in the repository, with the package in editable mode and the development
tools (`pytest` and `ruff`). Changes to the code take effect without reinstalling. You
can also use the command without activating the environment: `.venv/bin/logolith`.

When working in a virtual environment, you do not need `--break-system-packages` on
Debian, Ubuntu and other systems that protect the global Python (PEP 668).

### `install.sh` options

| Option | Purpose |
|---|---|
| `--pipx` | installs the command on the user's PATH instead of in `.venv` |
| `--no-editable` | copies the code instead of pointing to the repository |
| `--no-dev` | omits `pytest` and `ruff` |
| `--venv-path PATH` | uses a different directory for the virtual environment |
| `--check` | reports where logolith is installed, without installing anything |

## Version number

The version is derived from git tags. Between published versions it has a form like
`0.3.1.dev3+g1a2b3c4`, which identifies the exact commit; a `.d` suffix followed by a
date indicates that there were uncommitted changes.

It is computed at install time, not at run time. After switching commits, you must
reinstall for `logolith --version` to show the correct number.

## Checking what is installed

logolith can end up installed in four places: `pipx`, `uv tool`, the user's Python and
the repository environment. From a clone, this command checks them without modifying
anything:

```bash
./install.sh --check
```

This command prints its report in Spanish.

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

## Uninstalling

With the same tool you used to install:

```bash
pipx uninstall logolith
uv tool uninstall logolith
```

From a clone, `uninstall.sh` searches the four locations, shows what it finds and asks
for confirmation before deleting:

```bash
./uninstall.sh
```

| Option | Purpose |
|---|---|
| `--check` | reports what is installed, without uninstalling |
| `--only TYPE` | acts on a single one: `pipx`, `uv-tool`, `user-site` or `repo-venv` |
| `--yes`, `-y` | does not ask for confirmation |
| `--venv-path PATH` | looks for the virtual environment in a different directory |

Without `--only`, it acts on **all** the installations it finds, even if you specify
`--venv-path`. Combined with `--yes`, it deletes them without asking: in scripts, it is
best to narrow the scope with `--only`. Without an interactive terminal, it refuses to
continue unless `--yes` is used.

Logos already exported to other projects are left untouched and keep working.

If the shell still looks up the command after you uninstall it, `hash -r` clears the
path that bash cached in memory.
