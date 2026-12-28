# Integrating the logo into a CLI

## Python

`logolith eject` writes `logo.txt` with the art and `__init__.py` with `display_logo()`,
`build_logo_text()` and `render_logo()`. The target CLI only needs `rich`; it does not need
`logolith` installed.

### Startup guard

`render_logo()` always prints. Put the decision in the CLI's code, not in the generated module,
which is overwritten when you regenerate it:

```python
from rich.console import Console

from my_cli.logo import display_logo, render_logo


def show_logo() -> None:
    """Print the logo only on a terminal wide enough to hold it."""
    console = Console()
    width = max((len(line) for line in display_logo().splitlines()), default=0)
    if console.is_terminal and console.width >= width:
        render_logo()
```

With `NO_COLOR`, Rich prints the art without color: it needs no special handling.

### Text below the logo

To center the version or another line, use the same `width`:

```python
console.print(f"v{version}".center(width), style="dim", highlight=False)
```

### Shipping `logo.txt` in the package

If it is missing, the module uses an internal copy of the art and **does not warn**, so you have to
look in the wheel. With setuptools:

```toml
[tool.setuptools.package-data]
my_cli = ["logo/*.txt"]
```

If `packages` is written by hand, add `my_cli.logo` too. To check:

```bash
uv build --wheel && unzip -l dist/*.whl | grep logo
```

## Bash

`logolith eject --format bash` writes `logo.sh`, which defines `print_logo` and reads `logo.txt`
from its own directory:

```bash
source "$script_dir/logo/logo.sh"
print_logo
```

It already prints nothing outside a terminal, with `NO_COLOR` or with `TERM=dumb`. It does not check
the width: compare it with `tput cols` before calling it if the logo is wide. Install `logo.txt`
next to `logo.sh`.

## Rust, JavaScript, TypeScript, Go, C, C++, C# and PowerShell

The generated file carries the art and its colors: it does not read `logo.txt`, and to change the
logo you export again. Call its function once, at startup:

| Format | Call | Data |
|---|---|---|
| `rust` | `logo::print_logo()` | `logo::LINES` |
| `javascript`, `typescript` | `printLogo()` | `lines` |
| `go` | `logo.Print()` | `logo.Lines` |
| `c` | `logo_print()` | `logo_lines`, `LOGO_WIDTH` |
| `csharp` | `Logo.Print()` | `Logo.Lines`, `Logo.Width` |
| `powershell` | `Show-Logo` | `Get-Logo` (`Width` and `Lines`) |

It prints nothing outside a terminal, with `NO_COLOR`, with `TERM=dumb` or in the classic Windows
console. It does not check the width: compare the exported width (`WIDTH`, `width`, `Width`,
`LOGO_WIDTH` or `(Get-Logo).Width`) with the terminal. If the CLI draws its own screen, use the data
instead: lines of spans with their text, 24-bit color and 256-color index. The `README.md` written
by `--readme-out` has examples of both.

- **C and C++:** `--format c` writes `logo.h`. Define `LOGO_IMPLEMENTATION` in exactly one `.c` or
  `.cpp` file before including it. `logo_write(FILE *out, int truecolor)` writes to a `FILE *`
  without checking the terminal or the environment. Minimum: C99 or C++11.
- **C#:** `--format csharp` writes `Logo.cs`. Copy it into a .NET 8 or later project (C# 9 or later);
  prefer .NET 10 for new projects because .NET 8 support ended in November 2026. `Logo` is
  `internal static` in the global namespace. Its spans have `Text`, `R`, `G`, `B` and `Ansi256`.
- **PowerShell:** `--format powershell` writes `logo.ps1` in UTF-8 with BOM. Keep the BOM for
  Windows PowerShell 5.1. Dot-source it (`. ./logo/logo.ps1`) and call `Show-Logo`: it uses
  `Write-Host` and adds nothing to the output stream. Spans from `Get-Logo` have `Text`, `Rgb`
  (three components) and `Ansi256`.
- **Windows:** `logo_print`, `Logo.Print` and `Show-Logo` handle UTF-8 on Windows consoles. C and C#
  restore the previous output code page after printing.

## Other languages

Check first whether `logolith eject --help` offers a `--format` for the language. If not:

1. Export the data: `logolith eject --format json --manifest variants.json --pick 7 -o logo.json
   --readme-out logo.md`. It supports every mode.
2. Write the printing code in the CLI's language, following that guide. Never calculate the colors
   again: the file already has the ones the user chose.
3. Print nothing if the output is not a terminal or the width is not enough, and respect `NO_COLOR`.

## When to show it

Once per run: when the interactive menu or the welcome screen opens, not on every redraw or
subcommand.

## Changing an existing logo

- **Find out how it was made:** since logolith 0.5.0, the generated file starts with the version,
  how to install it and the exact `logolith eject` command (in JSON, the `command` field). Without it, look for the font by
  comparing `logo.txt` with `logolith gen`, and for the colors in the code.
- **Update it to a new version of logolith:** run that command from the project root.
- **Colors, font or mode:** show variants with `sheet`, starting from the font and the colors of
  that command, and run `eject` with the chosen one and the same paths. It overwrites the generated
  code: check first with `git diff` and `git log` whether someone edited it.
- **A logo that comes out in a single color:** look for a style applied to the whole block, such as
  `console.print(logo, style=...)` or `[cyan]{logo}[/cyan]`, and replace it with the generated code.
