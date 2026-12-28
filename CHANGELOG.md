# Changelog

All relevant changes to the project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/);
versioning follows [SemVer](https://semver.org/).

## [Unreleased]

## [0.5.0] — 2026-12-28

### Added

- Every exported file records the logolith version, how to install it and the exact `eject` command
  that generated the file, to update the logo or to try variants without guessing its font and
  colors. It has every choice explicit, also for logos exported from the wizard or from a manifest. In JSON they are the
  `logolith`, `install` and `command` fields.
- `logolith eject --format c` exports a single header for C99 and C++11 with `logo_print()`,
  `logo_write(FILE *, int)`, `logo_lines` and `LOGO_WIDTH`. It compiles once with
  `LOGO_IMPLEMENTATION` and needs no packages.
- `logolith eject --format csharp` exports `Logo.cs` for .NET 8 or later (C# 9 or later) with
  `Logo.Print()`, `Logo.Lines` and `Logo.Width`.
- `logolith eject --format powershell` exports `logo.ps1` in UTF-8 with BOM for Windows
  PowerShell 5.1 and PowerShell 7.4 or later, with `Show-Logo` and `Get-Logo`. All three formats
  support every gradient mode and carry the colors already calculated.

### Fixed

- The width exported with a logo is right when a compound emoji has more than one color.

## [0.4.0] — 2026-12-28

### Added

- `logolith eject --format rust|javascript|typescript|go` exports the logo as a single source file
  with no dependencies. It has a function that prints it and also exposes the art with its colors
  and its width, for programs that draw their own screen. It supports every gradient mode.
- `logolith eject --format json` exports the same data for any other language.

## [0.3.0] — 2026-12-26

### Fixed

- `install.sh --check` and `uninstall.sh` recognize installations made with
  `uv tool`. Previously they reported "(ninguna)" (none) while the command
  responded on PATH, and the uninstaller exited without deleting anything.
  `--only` accepts `uv-tool`.

- The inline fallback of the generated module no longer goes through Python's
  escape interpreter. It was pasted inside a triple-quoted block, and ASCII art
  is full of backslashes: out of the 571 fonts, 139 emitted `SyntaxWarning` in
  the target project, **48 silently produced a logo different from the one
  chosen**, and 5 generated a module that did not compile. Now the art is
  written line by line, escaped by `repr()`, which is the only thing that gives
  zero in all three counts (a raw literal lowers the numbers but not to zero).
  It is still readable in the generated file, which was the advantage of the
  block.

  The three recommended fonts hid the problem: `smblock` draws with Unicode
  blocks and does not have a single backslash. No test read `_FALLBACK`; now
  there is one covering six fonts, one for each symptom.

- `art.render()` no longer splits the wordmark into two blocks. pyfiglet wraps at
  80 columns by default, so in a wide font the last letters fell onto a second
  row below, with no warning. The damage was not aesthetic: the measured width
  of a split logo falls below the limit, so `width_of()` reported 69 columns
  for a banner that needs 80 and `recommend()` accepted a font that does not
  fit. It affected 46 of the 571 fonts; none of the three recommended ones,
  which is why it went unnoticed.
- Four right-to-left fonts (`jerusalem`, `ivrit`, `mshebrew210`, `mirror`) were
  padded on the left up to the wrap width. Disabling wrapping gave 9999-column
  logos. Justification is now fixed to the left: in the other 567 fonts not a
  byte changes.

### Added

- The interface is in English and Spanish: wizard, messages, errors and `--help`.
  `logolith language en|es` saves the choice, and the wizard also offers it with
  Ctrl+O. Without a saved choice it follows the system language. `LOGOLITH_LANG`
  takes precedence over everything.

- `logolith skill install|status|remove|path` manages the `ascii-logo` skill, which
  teaches coding agents to use logolith, for the user or for one project. It supports
  Claude Code and Codex, and does not overwrite a copy edited by hand without
  `--force`. The wizard also offers it with Ctrl+O.

- In the wizard catalog, → and ← go to the next and previous page from any
  option. Previously you had to go down to the end of the menu.

- `eject --format bash` generates `logo.sh`, a dependency-free script that
  defines `print_logo`, along with `logo.txt` and its guide. It uses 24-bit or
  256-color depending on the terminal and prints nothing outside a terminal,
  with `NO_COLOR` or with `TERM=dumb`. It supports only `vertical` mode.
  `--package` is still required for Python.

- Generated packages mention logolith: a link in the guide and a comment in the
  module header. The target CLI never prints it.

- Public `logolith.runtime` API, with `API_VERSION = 1`, font and mode catalog,
  and rendering to `rich.text.Text` using the same sample sheet code. It does
  not load the CLI; invalid selections and fonts that do not draw the wordmark
  raise `ValueError` before printing.
- `eject --runtime` generates a module with optional font, palette, mode, and
  seed, capability discovery, and a guide for declaring the `logo` extra. The
  frozen logo and its palette work with Rich alone; changes that require
  logolith fall back to the frozen logo with a `RuntimeWarning` if the runtime
  is missing or its API is incompatible.

- `art.classify()` and `art.profile()` measure the entire catalog for a specific
  wordmark and return width, height, whether the art is pure ASCII, and which
  tier it falls into (`compact`, `medium`, `wide`, `oversized`). There was
  nothing between the three recommended fonts and the alphabetical dump of the
  571: a font that fits in 36 columns and one that needs 180
  looked the same. Of the 571, 481 work as a logo. Measurement is per wordmark,
  not a fixed table, because width depends on the letters it gets.
- `logolith fonts` accepts `--tier`, `--ascii`, and `--top`, and shows width,
  height, charset, and whether the font draws anything. Seventeen draw nothing
  (`term` and `mnemonic` return the text untouched; `morse`, `hex`, and
  `binary` encode it) and because they are the narrowest in the catalog they
  headed the compact tier; in a sweep they are left hidden, and naming them
  with `-f` shows them.

- `uninstall.sh`. logolith can end up installed in four places at once — pipx,
  `uv tool`, the user's Python, and the repository environment — and each one is
  queried and uninstalled differently. `pipx uninstall` does not know about the
  others, so an old installation keeps responding on PATH after you think
  everything was cleaned up: finding it takes four commands and knowing in
  advance where to look. The uninstaller searches all four, shows what is
  there, asks for confirmation, and without a terminal refuses to delete
  anything unless given `--yes`. It also states what it does not touch: the
  `<package>/logo/` directories exported to other projects.
- `uninstall.sh --only pipx|uv-tool|user-site|repo-venv` limits uninstallation to a
  single one. Without the option it acts on everything it finds — which is the
  case it exists for — but passing `--venv-path` suggests the opposite, and
  combined with `--yes` it deletes without asking what the person who ran the
  command did not want to touch.
- `install.sh --check` and `uninstall.sh --check` report where logolith is
  installed, what version each copy reports, and which one responds on PATH.
  `install.sh` warns before installing if there is already another one
  elsewhere.

- `logolith fonts <text> --preview` draws the catalog art in pages instead of
  the table of numbers, with `--page` to choose the page. By default a page is
  two rows of the grid at the width of the terminal; `--top N` sets it to N
  fonts. Previously, seeing a font outside the three recommended ones meant
  reading a table of widths and then requesting it with `sheet -f` one at a
  time. It combines with `--tier` and `--ascii`.

### Changed

- Tiers are named in English inside the code: `art.TIER_LIMITS` and
  `FontProfile.tier` use `compact`, `medium`, `wide` and `oversized`. `--tier`
  accepts the names in both languages. Unless Spanish is the saved or system
  language, what used to be shown in Spanish is now in English.

- logolith needs Typer 0.20 or later. It declared 0.9, but did not start with it.

- logolith debuts a new logo: `dos_rebel` font, diagonal, from orange to light
  blue.

- The README becomes a brief overview with a color sample. The details are in
  `docs/installation.md` and `docs/guide.md`, which are the source of the
  manual.

- The documentation is now in English. The README, the two guides and the manual
  are also available in Spanish: `README_es.md`, `docs/instalacion.md`,
  `docs/guia.md` and `docs/output/manual/logolith-manual-es.pdf`.

- The module and guide that `eject` generates come out in English, with and
  without `--runtime`, including the module's warnings. They end up in external
  repositories. Already exported modules do not change.

- The wizard and `fonts` prepare the catalog faster. For PyFiglet 1.0.4's
  original fonts, only the glyphs for the text are decoded. PyFiglet's order,
  numbering, and rendering are preserved. Installation remains pure Python.

- Every wizard step after the text offers "← Back": it goes back one
  step and leaves what had already been chosen preselected (the font, on its
  page; the number of colors and each color; the mode; the orientation).
  Previously, if you did not like the options, the only way out was to cancel
  and start over. Declining the export confirmation returns to the last step
  instead of ending, and an invalid color is asked for again instead of
  aborting the wizard. Ctrl-C still exits at any step.
- The catalog page size comes from the terminal width: each page is two rows of
  the grid, with as many fonts per row as fit. At 80 columns there are about 5;
  at 200, more than 15. The width is read again on each page, and the next page
  starts exactly where the previous one ended even if the terminal changed size
  in between: no font is repeated or skipped.
- Catalog pages — in the wizard and in `fonts --preview` — are drawn in a grid:
  fonts are placed from left to right up to the terminal width and continue on
  the row below. One below the other, ten fonts took up several screens and
  could not be compared side by side, which is what the project promises.
  Numbering reads the same: left to right, top to bottom.
- The wizard no longer offers only the three recommended fonts: after the text
  it walks through the catalog drawn in pages, with the recommended ones first
  and filters by tier and ASCII. It measures the 571 fonts only once per text
  and numbers them the same as `fonts --preview`, so "number 23" is the same
  font in both paths.
- `art.recommend()` decides based on the classification, not just on width.
  Previously it compared raw widths, so fonts that draw nothing — the narrowest
  in the catalog by definition — could win; now they are excluded along with
  those over 12 lines. The preference for `slant` still stands, but the reason
  states which is the most compact font that draws well and how many fit in the
  narrow tier, so the rule is visible instead of hidden.
- `art.recommend_from()` takes an already-measured catalog: `logolith fonts`
  used to do two sweeps of two seconds each to show the table and the
  recommendation.

- The README splits installation into the two cases that actually exist —
  using the tool in another repository, or working on logolith — and adds an
  uninstallation section. Previously it mixed both modes in a list of recipes,
  without saying which one applied to each situation or how to undo them.
- `install.sh --help` now names `ruff` among the development dependencies
  omitted by `--no-dev`.

## [0.2.0] — 2026-09-07

It was not published: its changes are released for the first time in the next
version.

### Added

- Assisted generation. `logolith` with no arguments in an interactive terminal
  opens a guided flow: text, font preview, definition of one to three colors,
  mode, orientation, and confirmed export. Subcommands remain the stable
  contract for agents and automation — the wizard only gathers their decisions
  and does not add capabilities they do not have. Outside a TTY, the command
  with no arguments prints the help, so a pipe never sits waiting for an answer
  nobody will write.
- The wizard discovers packages in the current repository, including those
  under `src/`, and rejects any output path outside that root.
- `eject --readme-out` writes the integration guide next to the generated
  module.
- `install.sh`: installation into a local virtual environment, with `--pipx`,
  `--no-dev`, and `--no-editable`. On Debian/Ubuntu and other systems with PEP
  668 it avoids having to resort to `--break-system-packages`. When finished it
  reports the version that was installed, which is how you confirm which commit
  is running.
- Technical PDF manual and interactive architecture map, in `docs/output/`.
- `LICENSE` (MIT), `CONTRIBUTING.md`, `CHANGELOG.md`, and `.editorconfig`.
- ruff as linter and formatter, pinned in the `dev` extra.
- CI in GitHub Actions: the suite on Linux and macOS × Python 3.10–3.13, lint,
  and three jobs covering what the tests cannot see because they run inside
  the checkout — that the art ships in the wheel, that the ejected module
  renders in an environment where logolith does not exist, that without a
  terminal the help is printed instead of waiting for an answer, and that
  `install.sh` leaves the command usable.

### Changed

- **Breaking.** `eject` generates a self-contained `<package>/logo/` directory —
  `logo.txt`, `__init__.py`, and `README.md` — instead of a standalone
  `logo.py` with the art in `resources/`. The default for `--resource-rel`
  changes from `resources/logo.txt` to `logo/logo.txt`. A project that already
  integrated the previous version keeps working: the generated module did not
  change shape, only location. Reintegrating is rerunning `eject` with the new
  paths.
- `eject` no longer treats file output and stdout output as mutually
  exclusive: `--output` and `--readme-out` can be combined, and stdout receives
  the module only when no file was requested.
- The `logolith` logo itself is generated with `logolith` and lives in
  `logolith/logo/`, included as package data.
- `questionary` is a dependency of the distribution, not an extra: without it
  the command with no arguments would have no way to ask questions.
- The version is derived from git tags with setuptools-scm instead of being
  written in `pyproject.toml`. A hand-written number gets out of sync with what
  is installed without anything warning you: with `version = "0.2.0"` in the
  file, the installed command kept reporting `v0.1.0`. Now between releases you
  see `0.2.1.dev3+g1a2b3c4`, which identifies the exact commit, and publishing
  is moving the changelog and tagging.

### Fixed

- `requirements.txt` declared fewer dependencies than `pyproject.toml`.
- The logo had stopped shipping in the installed package: `logo/*.txt` was not
  declared as package data.

## [0.1.0] — 2026-08-30

Initial import. It was not published.

### Added

- The `sheet` matrix: every combination of font × palette × mode, together and
  numbered, because a logo is chosen next to the alternatives, not one at a
  time.
- `preview`, `gen`, `eject`, `fonts`, `palette`, and `modes`.
- Four coloring modes, in a single place and as self-contained functions.
  `eject` embeds the source code of the chosen mode with `inspect.getsource()`,
  so what is previewed is literally what gets integrated.
- Target project palette discovery, so the logo inherits an identity that
  already exists instead of inventing one.
- JSON manifests, so the choice can be made in one step and consumed in
  another.
