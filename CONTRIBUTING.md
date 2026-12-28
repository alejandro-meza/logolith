# Contributing

Bug reports, proposals and changes are welcome.

- [Reporting a bug or proposing an improvement](#reporting-a-bug-or-proposing-an-improvement)
- [Submitting a change](#submitting-a-change)
- [Setting up the environment](#setting-up-the-environment)
- [Code structure](#code-structure)
- [Project rules](#project-rules)
- [Common tasks](#common-tasks)
- [Tests](#tests)
- [Commits](#commits)
- [Publishing a release](#publishing-a-release)

## Reporting a bug or proposing an improvement

Open an [issue](https://github.com/alejandro-meza/logolith/issues). For a bug, include:

- the output of `logolith --version` and your operating system;
- the full command and the logo text;
- what you expected and what happened. If it is a color problem, add the values of `TERM` and
  `COLORTERM` and a screenshot.

## Submitting a change

1. If the change is large or alters one of the [project rules](#project-rules), open an issue
   first to agree on the approach.
2. Make a fork and create a branch from `main`.
3. Write the change with its tests.
4. If it affects people using logolith, note it in `CHANGELOG.md` under `[Unreleased]` in the
   same commit.
5. Make sure everything passes:

   ```bash
   pytest
   ruff check .
   ruff format --check .
   ```

6. Open a pull request explaining what changes and why.

CI repeats those checks on Linux and macOS, with Python 3.10 to 3.14.

## Setting up the environment

```bash
git clone https://github.com/alejandro-meza/logolith.git
cd logolith
./install.sh
. .venv/bin/activate
```

`install.sh` creates `.venv` with the package in editable mode, `pytest` and `ruff`. The
[installation guide](docs/installation.md#working-on-the-code) details the options.

The version of `ruff` is pinned in `pyproject.toml` because the formatting changes between
versions. Updating it and reformatting the code go in a single commit.

`shellcheck` is optional: if it is not installed, its test is skipped locally, but CI
requires it.

## Code structure

`logolith/` is the package that is distributed. Each module has a single responsibility:

| Module | Responsibility |
|---|---|
| `cli.py` | the Typer subcommands; the logic lives in the other modules |
| `wizard.py` | the wizard |
| `art.py` | the ASCII art: rendering, measurements and font catalog |
| `_catalog.py` | fast reading of the fonts, used by `art.py` |
| `palettes.py` | palette detection and validation |
| `colorize.py` | the gradient modes |
| `sheet.py` | the sample sheet and its manifest |
| `scaffold.py` | exporting to Python |
| `bash_scaffold.py` | exporting to Bash |
| `spans.py` | the art with its colors resolved, for the exports below |
| `rust_scaffold.py`, `js_scaffold.py`, `go_scaffold.py` | exporting to Rust, to JavaScript and TypeScript, and to Go |
| `c_scaffold.py`, `csharp_scaffold.py`, `powershell_scaffold.py` | exporting to C and C++, to C#, and to PowerShell |
| `json_export.py` | exporting to JSON |
| `provenance.py` | the version and the command that every export records |
| `runtime.py` | the public API |
| `i18n.py`, `messages/` | the interface language and its texts |
| `helptext.py` | the translation of `--help` and of usage errors |
| `settings.py` | the user's saved settings |
| `skillinstall.py`, `skill/` | the skill for coding agents and its installation |
| `logo/` | the logolith logo, exported with the tool itself |

The [architecture map](docs/output/mapas/arquitectura-mapa.html) shows how they relate to
each other. It is an HTML file: you need to download it and open it in a browser.

## Project rules

They define what logolith is. A change that breaks one of these rules is not accepted.

1. **What is shown is what is exported.** Gradients are calculated in one place,
   `colorize.py`. `scaffold.py` copies the source code of the chosen mode with
   `inspect.getsource()`, and the other exports write the colors already calculated. A
   second implementation could produce a result different from the one the user chose.
2. **Modes are self-contained.** A mode function does not import other modules from the
   package, because its code is copied into the target project. It can import the standard
   library and `rich` inside the function.
3. **Trailing spaces in the art are not trimmed.** All lines have the same width so the
   gradient stays aligned. `.editorconfig` and the `ruff` configuration protect them.
4. **Subcommands are the contract.** They are deterministic and ask no questions. The wizard
   is never the only way to access a feature.
5. **The wizard never exports without confirmation or outside the repository.** The
   confirmation names the files, and paths are validated against the root of the current
   repository.
6. **Every piece of text has its own language.** What logolith shows the user goes in the message
   catalogs, in every language it supports. What `eject` generates is in English, because it
   ends up in other repositories. New code, with its comments and tests, is also in English;
   some of the earlier code is still in Spanish. The documentation is in English, and the
   README and the guides also have a Spanish version.

## Common tasks

### Adding a gradient mode

1. Write the function `<name>(logo, colors) -> Text` in `colorize.py`, with the docstring in
   English. The function name is the name of the mode.
2. Add it to `MODES`, and its description to `messages/core.py` as `mode.<name>`.
3. If it uses randomness, accept `seed` and honor it: the result must be reproducible.
4. Add it to the modes table in `docs/guide.md` and `docs/guia.md`.

The tests parameterized over `MODES` cover the new mode without adding anything.

### Adding or changing a text

Texts are in `logolith/messages/`, by area, with one entry per language, and the code asks for
them with `t("area.name")`. The `--help` texts are the exception: they are written in English in
the command, and `messages/help.py` has their translations. A test checks that no translation is
missing or left over.

To add a language, add it to `LANGUAGES` in `i18n.py` and to every entry.

### Changing what `eject` generates

The output is compared byte for byte with the examples in `tests/fixtures/eject/`. If the
change is intentional, regenerate them and review the diff. For example, for
`smblock_vertical`:

```bash
logolith eject demo --package demo_cli --colors '#3cff3c,#008000' \
    --font smblock --mode vertical \
    -o tests/fixtures/eject/smblock_vertical/module.py.txt \
    --readme-out tests/fixtures/eject/smblock_vertical/README.md
```

The version and the command at the top of each file are left out of the comparison.

The name of each directory indicates the font and the mode. The one for `noise` uses
`--seed 3`.

The examples of Rust, JavaScript, TypeScript, Go, C, C# and PowerShell come from the same
command, with the name of the file each one uses (`mod.rs`, `index.js`, `index.ts`, `logo.go`,
`logo.h`, `Logo.cs` and `logo.ps1`):

```bash
logolith eject demo --format rust --colors '#ea580c,#b3497c,#7c3aed' \
    --font smblock --mode diagonal \
    -o tests/fixtures/eject/rust_diagonal/mod.rs \
    --readme-out tests/fixtures/eject/rust_diagonal/README.md
```

### Adding an export language

1. Write `<language>_scaffold.py` with `build_module(lines, *, mode, colors)` and
   `build_readme()`. It receives the spans of `spans.py` and does not calculate any color.
2. Add it to `EjectFormat` and `SPAN_FORMATS` in `cli.py`, and to `NATIVE` in
   `tests/test_native_export.py`.
3. The printing function follows the rule described by `TERMINALS` in `tests/native_export.py`.
4. Test the exported code with the tools of the language, and add them to the `exports` jobs in
   `ci.yml`.

### Changing the public API

`logolith/runtime.py` is the only stable API, because it is used by modules already exported
with `--runtime`. Adding functions or optional parameters is compatible. `API_VERSION` only
increases with a breaking change. `art` and `colorize` are internal.

### Changing the documentation

- `README.md` is the overview, in English. It uses absolute links because it is also shown
  on PyPI. `README_es.md` is the same in Spanish: a change to one also goes into the other.
- `docs/installation.md` and `docs/guide.md` contain the details. Their Spanish versions are
  `docs/instalacion.md` and `docs/guia.md`, and they also change together.
- `logolith/skill/ascii-logo/` is the skill that `logolith skill install` copies. If a command
  or an option it mentions changes, update it too.
- `docs/output/` is generated from those sources and is not edited by hand. The project
  maintainer regenerates it; you do not need to include it in a pull request.

## Tests

Tests are named `test_<behavior>`. Successful CLI cases use Typer's `CliRunner`; failures
check the exception or the exit code.

The most important one is `test_generated_module_renders_like_the_sheet`: it runs the
generated module and requires it to render the same thing as the sample sheet, character by
character, in every mode.

Modules exported with `--runtime` are tested in an isolated process that only sees `rich`,
to confirm that they work without logolith. Exporting to Bash is tested with `/bin/bash` in
a pseudoterminal.

The tests marked `toolchain` compile and run the exported Rust, JavaScript, TypeScript, Go, C,
C++, C# and PowerShell. Without `cargo`, `node`, `tsc`, `go`, a C/C++ compiler, `dotnet` or `pwsh`
they are skipped locally, but CI requires them: `pytest -m "not toolchain"` leaves them out.

CI covers what the suite cannot see from the repository: the package contents, the exported
code in an environment without logolith, the CLI without a terminal and the installation
scripts. If the change touches any of those areas, check `.github/workflows/ci.yml`.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/en/), in Spanish and in the
imperative: `feat: agregar el modo radial`. Types in use: `feat`, `fix`, `docs`, `test`,
`refactor`, `build`, `ci` and `chore`. A `!` marks a breaking change: `feat!:`.

## Publishing a release

Only for the project maintainer. The version is derived from the tag with setuptools-scm, so
there is no number to edit.

1. Move the contents of `[Unreleased]` to a `## [X.Y.Z] — YYYY-MM-DD` section and push the
   commit to `main`.
2. Do a test run: run the `Release` workflow manually with the planned version. It publishes
   to TestPyPI as `X.Y.Z.devN` and never reaches PyPI.
3. Install and test that package.
4. Create the annotated tag `vX.Y.Z` and push it. That publishes to PyPI, and a published
   number cannot be reused.
