<div align="center">

<h1><img src="https://raw.githubusercontent.com/alejandro-meza/logolith/main/docs/img/logo.svg" width="520" alt="logolith"></h1>

**Color ASCII logos for terminal CLIs: compare them side by side, pick one, export it as code.**

[![CI](https://github.com/alejandro-meza/logolith/actions/workflows/ci.yml/badge.svg)](https://github.com/alejandro-meza/logolith/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/alejandro-meza/logolith/blob/main/LICENSE)

**English** · [Español](https://github.com/alejandro-meza/logolith/blob/main/README_es.md)

[Installation](#installation) ·
[Getting started](#getting-started) ·
[User guide](https://github.com/alejandro-meza/logolith/blob/main/docs/guide.md) ·
[Changelog](https://github.com/alejandro-meza/logolith/blob/main/CHANGELOG.md)

<img src="https://raw.githubusercontent.com/alejandro-meza/logolith/main/docs/img/sample-sheet.png" width="640" alt="The logolith wizard: the text my-program in the five gradient modes, from orange to violet, and the menu to choose one">

</div>

Choosing a logo for a CLI means combining a font, a palette and a gradient, and those
decisions cannot be judged one at a time. `logolith` prints every combination together,
numbered. The answer becomes a number, and that number becomes files ready to drop into
your project.

## Features

- **Side-by-side comparison.** One numbered sheet with every combination of font, palette
  and mode, drawn in the terminal where the logo will be used.
- **Full catalog.** More than 500 FIGlet fonts, measured for your text and filterable by
  width or by pure ASCII.
- **Your project's colors.** Detects the colors your project already uses, or takes the
  ones you give it. It never suggests a palette of its own.
- **No strings attached.** Exports to Python, Bash, Rust, JavaScript, TypeScript, Go, C/C++,
  C# and PowerShell, or to JSON for any other language. Your project does not need logolith.
- **Faithful output.** What the sheet shows is what your CLI prints: both use the same color
  calculation.
- **Scriptable.** Every step has a deterministic subcommand that asks no questions, and a
  skill teaches coding agents to use them.

The interface is in English and Spanish: `logolith language es` changes it. Exported code is
always in English.

## Installation

Requires Python 3.10 or later.

```bash
pipx install logolith
```

Or with `uv`:

```bash
uv tool install logolith
```

The [installation guide](https://github.com/alejandro-meza/logolith/blob/main/docs/installation.md) covers installing from a clone,
updating, uninstalling and fixing duplicate installations.

## Getting started

### With the wizard

From the root of the project that needs the logo:

```bash
logolith
```

The wizard walks you through text, font, colors and gradient, with a preview at each step.
It never exports anything without confirmation.

### With commands

```bash
# 1. Compare the variants, using the colors your project already has
logolith sheet "mi-cli" --project . --mode all --manifest variants.json

# 2. Export the one you picked; number 7 in this example
logolith eject --manifest variants.json --pick 7 --package mi_cli \
    -o mi_cli/logo/__init__.py \
    --resource-out mi_cli/logo/logo.txt \
    --readme-out mi_cli/logo/README.md
```

If your project has no colors yet, use `--color "#2563eb"` instead of `--project`.

In your CLI, a single call at startup is enough:

```python
from mi_cli.logo import render_logo

render_logo()
```

## Export formats

| Target | Option | Generates | Requires |
|---|---|---|---|
| Python | default | module with `render_logo()` | `rich` |
| Configurable Python | `--runtime` | the same, with swappable font and mode | `rich`; logolith is optional |
| Bash | `--format bash` | script with `print_logo` | Bash 3.2 or later |
| Rust | `--format rust` | module with `print_logo()` and the colored art | Rust 1.70 or later |
| JavaScript | `--format javascript` | ES module with `printLogo()` and the colored art | Node 20 or later |
| TypeScript | `--format typescript` | the same, with types | Node 20 or later |
| Go | `--format go` | package with `logo.Print()` and the colored art | Go 1.21 or later |
| C and C++ | `--format c` | single header with `logo_print()` and the colored art | C99 or C++11 or later |
| C# | `--format csharp` | `Logo` class with `Logo.Print()` and the colored art | .NET 8 or later (C# 9 or later) |
| PowerShell | `--format powershell` | script with `Show-Logo` and `Get-Logo` | Windows PowerShell 5.1 or PowerShell 7.4 or later |
| Others | `--format json` | the art and its colors as data | a JSON reader |

On request, every export also writes the art to `logo.txt` and an integration guide. The
[user guide](https://github.com/alejandro-meza/logolith/blob/main/docs/guide.md#exporting) describes each format in detail.

## Commands

| Command | Purpose |
|---|---|
| `logolith` | opens the wizard |
| `logolith sheet` | prints the numbered sample sheet |
| `logolith preview` | shows a single variant |
| `logolith fonts` | browses and measures the font catalog |
| `logolith palette` | detects a project's colors |
| `logolith modes` | lists the gradient modes |
| `logolith gen` | generates the art without color |
| `logolith eject` | exports the chosen variant |
| `logolith language` | shows or changes the interface language |
| `logolith skill` | installs the skill for coding agents |

`logolith <command> --help` shows every option.

## Documentation

- [User guide](https://github.com/alejandro-meza/logolith/blob/main/docs/guide.md): fonts, colors, gradients, exporting and automation.
- [Installation](https://github.com/alejandro-meza/logolith/blob/main/docs/installation.md): methods, versions and uninstalling.
- [PDF manual](https://github.com/alejandro-meza/logolith/blob/main/docs/output/manual/logolith-manual.pdf): both guides in a single document.
- [Performance](https://github.com/alejandro-meza/logolith/blob/main/benchmarks/README.md): catalog reading measurements.

## Contributing

[CONTRIBUTING.md](https://github.com/alejandro-meza/logolith/blob/main/CONTRIBUTING.md) explains how to set up the environment, how
the code is organized and the project rules. Bug reports and proposals are welcome in
[Issues](https://github.com/alejandro-meza/logolith/issues).

## License

[MIT](https://github.com/alejandro-meza/logolith/blob/main/LICENSE) © Alejandro Meza
