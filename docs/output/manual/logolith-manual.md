---
title: logolith
subtitle: ASCII logo generator for CLIs
author: Technical documentation
date: 28/12/2026
lang: en-US
---

Installing logolith, using the wizard, automating it and integrating ASCII logos into terminal tools.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Contents

1. Installation

2. User guide

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Installation

Requires Python 3.10 or later. There are two cases: using logolith in other projects or
working on its code.

## Using logolith

`pipx` and `uv tool` install the command into `~/.local/bin`, with its dependencies
isolated from the system Python.

```bash
pipx install logolith
```

```bash
uv tool install logolith
```

To update: `pipx upgrade logolith` or `uv tool upgrade logolith`.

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

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# User guide

logolith separates choosing a logo into four decisions: the text, the font, the colors
and the gradient mode. You can make them with the wizard or with subcommands; both ways
produce the same result.

## With the wizard

`logolith` with no arguments, in a terminal, opens a guided run with a preview at each
step. At the end it offers to export to one of the packages it finds in the current
repository, also inside `src/`:

```text
<package>/logo/
├── logo.txt
├── __init__.py
└── README.md
```

Exporting asks for confirmation and does not accept paths outside the repository.

- **Back:** every step after the text has "← Back", which keeps what you have already chosen.
- **Cancel:** Ctrl-C exits without exporting anything.
- **Catalog pages:** → and ← go to the next and previous page.
- **Options:** Ctrl+O, while typing the text, opens the interface language and the
  [skill for agents](#using-logolith-from-an-agent). What you change there applies right away.

The wizard only exports to Python. For other languages or `--runtime`, use [`eject`](#exporting).

## With commands

Subcommands are deterministic and ask no questions, so they are useful for scripts.

```bash
# 1. What colors the target project already uses
logolith palette /path/to/project

# 2. The sample sheet, numbered
logolith sheet "mi-cli" --project /path/to/project --mode all --manifest variants.json

# 3. Export the chosen variant
logolith eject --package mi_cli --manifest variants.json --pick 7 \
    -o mi_cli/logo/__init__.py --resource-out mi_cli/logo/logo.txt \
    --readme-out mi_cli/logo/README.md
```

The manifest stores all the data for each variant. That is why `--pick 7` is enough to
reproduce the choice later.

## Choosing the font

`sheet` compares three recommended fonts by default. To see the rest of the catalog:

```bash
logolith fonts "mi-cli" --preview                      # first page, at terminal width
logolith fonts "mi-cli" --preview --top 20 --page 2    # fonts 21 to 40
logolith fonts "mi-cli" --preview --tier medium --ascii # medium width only and pure ASCII
```

The recommended ones (★) come first and then the rest, from narrowest to widest. Only
fonts that work as a logo for that text appear: those that draw it and fit within 80
columns and 12 lines. The wizard uses the same order and the same numbering.

`--tier` accepts `compact`, `medium`, `wide` and `oversized`, or their names in Spanish. Without `--preview`, `fonts`
shows a table with the measurements.

## Choosing the colors

logolith does not come with a palette of its own: colors are part of the identity of the
project that will use the logo. There are four ways to specify them, which can be
combined and repeated:

| Option | Source |
|---|---|
| `--project PATH` | the colors the project already uses, ordered by frequency |
| `--color "#2563eb"` | a color, from which a dark-to-light ramp is derived |
| `--blend "#cc0000:#00aaaa"` | the blend of two colors |
| `--palettes-file palettes.json` | palettes defined by hand |

Format of `--palettes-file`, with each triple in dark, medium and light order:

```json
{
  "blue":  {"ramp": ["#000080", "#0000cc", "#5c8cff"], "note": "no semantic meaning"},
  "green": {"ramp": ["#004d00", "#008000", "#3cff3c"], "note": "ok status"}
}
```

The gradient goes from light to dark; `--dark-to-light` reverses it.

## Choosing the gradient mode

| Mode | Effect |
|---|---|
| `zones` | three bands: left, center and right (default) |
| `horizontal` | continuous gradient across the width |
| `vertical` | gradient from top to bottom, one color per line |
| `diagonal` | diagonal gradient |
| `noise` | a random tone from the ramp on each character |

`--mode` can be repeated, and `--mode all` includes all of them. `noise` uses `--seed` so
that the result is always the same.

## Exporting

`eject` writes the art, the code that colors it and an integration guide. The code and
the guide come out in English and mention logolith in a comment and in the text. The CLI
that uses the logo never prints that mention.

The generated file starts with the logolith version, how to install it and the exact command that
produced the file, ready to copy (in JSON, the `logolith`, `install` and `command` fields):

```text
// Version 0.5.0. To install it: pipx install logolith==0.5.0
// To generate this file again, run in Bash from the project root:
//   logolith eject mi-cli --format rust --font slant --mode diagonal \
//       --colors '#2563eb,#0f766e' -o src/logo/mod.rs
```

Run it to update the logo with a new version of logolith, or change its font, mode or colors to
try a variant. The command has every choice explicit, even if the logo came from the wizard or
from a manifest. Paths start at the root of the repository; a path outside it keeps only the file
name, so personal folders are not published.

### Python

It is the default format. The generated module defines `render_logo()` and only depends
on `rich`:

```python
from mi_cli.logo import render_logo

render_logo()
```

It includes a copy of the art in case `logo.txt` is missing from the installation. Even
so, it is a good idea to declare `logo.txt` as package data.

### Bash

```bash
logolith eject "mi-cli" --format bash --colors '#2563eb,#0f766e' --font smblock \
    -o logo/logo.sh --resource-out logo/logo.txt --readme-out logo/README.md
```

`logo.sh` defines `print_logo` and reads `logo.txt` from its own directory:

```bash
source "$script_dir/logo/logo.sh"
print_logo
```

- **Colors:** 24-bit if `COLORTERM` is `truecolor` or `24bit`; otherwise, the 256-color
  palette.
- **No color:** prints nothing if the output is not a terminal, if `NO_COLOR` is not
  empty or if `TERM` is `dumb`.
- **Compatibility:** Bash 3.2 or later, also with `set -euo pipefail`.
- **Modes:** only `vertical`, which is the one it uses by default.

### Rust, JavaScript, TypeScript, Go, C, C++, C# and PowerShell

```bash
# Rust
logolith eject "mi-cli" --format rust --colors '#2563eb,#0f766e' --mode diagonal \
    -o src/logo/mod.rs --readme-out src/logo/README.md

# JavaScript, or TypeScript with --format typescript and index.ts
logolith eject "mi-cli" --format javascript --colors '#2563eb,#0f766e' --mode diagonal \
    -o src/logo/index.js --readme-out src/logo/README.md

# Go
logolith eject "mi-cli" --format go --colors '#2563eb,#0f766e' --mode diagonal \
    -o internal/logo/logo.go --readme-out internal/logo/README.md

# C, also for C++
logolith eject "mi-cli" --format c --colors '#2563eb,#0f766e' --mode diagonal \
    -o src/logo.h --readme-out src/README.md

# C#
logolith eject "mi-cli" --format csharp --colors '#2563eb,#0f766e' --mode diagonal \
    -o Logo/Logo.cs --readme-out Logo/README.md

# PowerShell
logolith eject "mi-cli" --format powershell --colors '#2563eb,#0f766e' --mode diagonal \
    -o logo/logo.ps1 --readme-out logo/README.md
```

Each one is a single file that needs no packages and already carries the art and its colors:

| Language | Function | Data | Minimum version |
|---|---|---|---|
| Rust | `logo::print_logo()` | `logo::LINES` | Rust 1.70 |
| JavaScript and TypeScript | `printLogo()` | `lines` | Node 20, with ES modules |
| Go | `logo.Print()` | `logo.Lines` | Go 1.21 |
| C and C++ | `logo_print()` | `logo_lines`, `LOGO_WIDTH` | C99 or C++11 |
| C# | `Logo.Print()` | `Logo.Lines`, `Logo.Width` | .NET 8 (C# 9); .NET 10 recommended |
| PowerShell | `Show-Logo` | `Get-Logo` | Windows PowerShell 5.1 or PowerShell 7.4 |

- **Data:** each line is a list of spans with their text, their 24-bit color and the closest one
  of the 256-color palette. Use it if your CLI draws its own screen.
  The width in terminal columns is `WIDTH` in Rust, `width` in JavaScript and TypeScript,
  `Width` in Go, `LOGO_WIDTH` in C and `Logo.Width` in C#. PowerShell's `Get-Logo` returns an
  object with `Width` and `Lines`; its spans have `Text`, `Rgb` (three values) and `Ansi256`.
  In C, `logo_lines` has `spans` and `count` per line, and spans have `text`, `rgb` and `ansi256`.
  C# spans have `Text`, `R`, `G`, `B` and `Ansi256`.
- **Colors:** 24-bit if `COLORTERM` is `truecolor` or `24bit`, or if `WT_SESSION` is not
  empty, as in Windows Terminal; otherwise, the 256-color palette.
- **No color:** the function prints nothing if the output is not a terminal, if `NO_COLOR` is not
  empty or if `TERM` is `dumb`. Without `TERM`, it needs `WT_SESSION` or `TERM_PROGRAM`: the
  classic Windows console sets none of them, so it shows no logo either.
- **Modes:** all of them.
- **Changing the logo:** export again. The program does not read `logo.txt`: `--resource-out`
  writes it only as a reference.

For C and C++, define `LOGO_IMPLEMENTATION` in exactly one `.c` or `.cpp` file and include
`logo.h` normally from the others:

```c
#define LOGO_IMPLEMENTATION
#include "logo.h"

int main(void) {
    logo_print();
    return 0;
}
```

`logo_write(FILE *out, int truecolor)` writes to a `FILE *` without checking the terminal or
the environment, for example a serial stream: pass nonzero for 24-bit color or `0` for 256.
On a system without terminals, define `LOGO_NO_TERMINAL` to leave out `logo_print()` and the
system headers it needs.
On Windows, `logo_print()` and `Logo.Print()` switch the console to UTF-8 while printing and
restore the previous code page afterwards.

For C#, copy `Logo.cs` into the project and call `Logo.Print()` at startup. `Logo` is an
`internal static` class in the global namespace, so any file in the same project can call it.
.NET 8 support ended in November 2026: it remains the minimum version, and .NET 10 is the
recommended one.

For PowerShell, dot-source the script (run it with `.` in the current scope) and call
`Show-Logo`. Keep its UTF-8 BOM: Windows PowerShell 5.1 reads a script without one in the local
code page.

```powershell
. ./logo/logo.ps1
Show-Logo
```

`Show-Logo` writes with `Write-Host` and returns nothing, so `$saved = Show-Logo` leaves
`$saved` empty and the logo never mixes with the command's data. It also prints nothing if
`$PSStyle.OutputRendering` is `PlainText`.

### JSON

For a language without an export of its own, `--format json` gives the same data:

```bash
logolith eject "mi-cli" --format json --colors '#2563eb,#0f766e' -o logo.json
```

```json
{
  "logolith": "0.5.0",
  "install": "pipx install logolith==0.5.0",
  "command": "logolith eject mi-cli --format json --font slant --mode zones --colors '#2563eb,#0f766e' -o logo.json",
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

`version` only increases if a field is removed or changes its meaning. `--readme-out` writes a
guide with the escape sequences and with the cases in which nothing should be printed.

### Python with swappable font and mode

With `--runtime`, the chosen logo stays fixed as the default value, and the CLI can offer
other fonts and modes if logolith is installed:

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

| Change | Requires logolith |
|---|---|
| None, or only the palette | no |
| The font or the mode | yes |
| The seed, in `noise` mode | yes |

The target project declares it as an optional dependency:

```toml
[project.optional-dependencies]
logo = ["logolith>=0.3,<1"]
```

If logolith is missing or its version is incompatible, the default logo is printed with
the requested palette and a `RuntimeWarning`. If it is available and the font or mode is
not valid, `render_logo()` raises a `ValueError` before printing.

## Using logolith from an agent

An agent cannot see the terminal colors, so it cannot choose a logo. The manifest splits
up the work:

1. The agent builds the `sheet` command with `--manifest`.
2. A person runs it in their terminal and replies with a number.
3. The agent exports that variant with `eject --manifest … --pick`.

If the output of `sheet` is not a terminal, the command warns about it.

The `ascii-logo` skill explains this flow to the agent. It is installed for your user, in
every project, or for a single one:

```bash
logolith skill install --user
logolith skill install --project --path /path/to/project
logolith skill status
```

It is copied to `.claude/skills/`; with `--agent codex`, to `.codex/skills/`. To update it
after updating logolith, repeat `install`. If someone edited the copy, `install` and
`remove` leave it alone unless you add `--force`. `logolith skill remove` deletes it, with
the same options.

`resources/show_variants.py` offers the same sample sheet from a clone of the repository.
It needs logolith's dependencies, but not the installed command:

```bash
python3 resources/show_variants.py "mi-cli" --project /path/to/project \
    --top 3 --manifest variants.json
```

## Interface language

logolith speaks English and Spanish. By default it follows the system language, and uses
English if it does not have it.

```bash
logolith language        # shows the current one and where it comes from
logolith language es     # saves it
```

The choice is saved in `~/.config/logolith/config.toml`, or under `XDG_CONFIG_HOME` if it is
set. `LOGOLITH_LANG=en` takes precedence over what is saved, which is useful in scripts.

The language does not change commands, options or exported files. The notes and palette
descriptions saved in a manifest do come out in the current language.

## Python API

`logolith.runtime` is the public and stable API:

| Name | Returns |
|---|---|
| `API_VERSION` | the contract version, currently `1` |
| `fonts()` | the available fonts |
| `modes()` | the gradient modes |
| `render(wordmark, *, font, colors, mode="zones", seed=0)` | the logo as `rich.text.Text`, without printing it |

`API_VERSION` only increases on an incompatible change. A font that cannot draw the
requested text raises a `ValueError`.

## Why the result matches the sample sheet

Gradient modes are defined in a single place, `logolith/colorize.py`.

- **Python:** `eject` copies the source code of the chosen mode into the generated module.
- **The other formats:** `eject` calculates the colors with that same code and writes them into
  the file.

That way there is no second implementation that could give a different result. A test
compares the sample sheet with the generated module, character by character, in all
modes.
