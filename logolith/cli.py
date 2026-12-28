"""Punto de entrada de logolith. Solo orquesta: la lógica vive en los módulos.

Comandos, de más usado a menos:

    sheet     la hoja de contactos: todas las variantes numeradas, para elegir
    preview   una sola variante, ya elegida
    gen       el arte pelado a .txt, sin color
    eject     el módulo de Python o el script de Bash para el CLI destino
    fonts     qué fuentes hay y cuánto mide el wordmark en cada una
    palette   qué colores usa ya un proyecto
    modes     qué modos de coloreado existen
    language  el idioma de la interfaz
    skill     la skill para agentes de código
"""

from __future__ import annotations

import sys
from collections import Counter
from collections.abc import Callable
from enum import Enum
from functools import partial
from pathlib import Path
from typing import NamedTuple

import typer
from rich import box
from rich.console import Console
from rich.table import Table

from . import (
    __version__,
    art,
    bash_scaffold,
    c_scaffold,
    colorize,
    csharp_scaffold,
    go_scaffold,
    i18n,
    js_scaffold,
    json_export,
    powershell_scaffold,
    provenance,
    rust_scaffold,
    scaffold,
    settings,
    sheet,
    skillinstall,
    spans,
)
from . import palettes as palettes_mod
from .art import DEFAULT_FONTS, FontNotFound
from .helptext import LocalizedGroup
from .i18n import t
from .palettes import PaletteError
from .sheet import SheetError

console = Console()
error_console = Console(stderr=True)

app = typer.Typer(
    name="logolith",
    cls=LocalizedGroup,
    # Every help text here is in English; messages/help.py has the translations.
    help="ASCII logo sample sheets for terminal CLIs.",
    no_args_is_help=False,
    add_completion=False,
)

skill_app = typer.Typer(
    no_args_is_help=True, help="Manage the skill that teaches coding agents to use logolith."
)
app.add_typer(skill_app, name="skill")


class EjectFormat(str, Enum):
    python = "python"
    bash = "bash"
    rust = "rust"
    javascript = "javascript"
    typescript = "typescript"
    go = "go"
    c = "c"
    csharp = "csharp"
    powershell = "powershell"
    json = "json"


class SpanFormat(NamedTuple):
    """How to export to a language that receives the art with its colors resolved."""

    #: Receives the lines of `spans.split`, with `mode` and `colors` as keywords.
    build_module: Callable[..., str]
    build_readme: Callable[[], str]
    #: The function to call at startup, or None if the export is only data.
    function: str | None
    #: How a comment starts, or None if the format has no comments.
    comment: str | None = "//"
    encoding: str = "utf-8"


SPAN_FORMATS = {
    EjectFormat.rust: SpanFormat(
        rust_scaffold.build_module, rust_scaffold.build_readme, "logo::print_logo()"
    ),
    EjectFormat.javascript: SpanFormat(
        js_scaffold.build_module, js_scaffold.build_readme, "printLogo()"
    ),
    EjectFormat.typescript: SpanFormat(
        partial(js_scaffold.build_module, typescript=True),
        partial(js_scaffold.build_readme, typescript=True),
        "printLogo()",
    ),
    EjectFormat.go: SpanFormat(go_scaffold.build_module, go_scaffold.build_readme, "logo.Print()"),
    EjectFormat.c: SpanFormat(
        c_scaffold.build_module, c_scaffold.build_readme, "logo_print()", comment="/*"
    ),
    EjectFormat.csharp: SpanFormat(
        csharp_scaffold.build_module, csharp_scaffold.build_readme, "Logo.Print()"
    ),
    EjectFormat.powershell: SpanFormat(
        powershell_scaffold.build_module,
        powershell_scaffold.build_readme,
        "Show-Logo",
        comment="#",
        # Windows PowerShell 5.1 reads a file without a byte order mark in the local code page.
        encoding="utf-8-sig",
    ),
    EjectFormat.json: SpanFormat(json_export.build_module, json_export.build_readme, None, None),
}


Agent = Enum("Agent", {name: name for name in skillinstall.AGENT_DIRS}, type=str)
InterfaceLanguage = Enum("InterfaceLanguage", {code: code for code in i18n.LANGUAGES}, type=str)


def _fail(message: str) -> None:
    """Un error de uso es un mensaje, no un traceback."""
    error_console.print(f"[red]✗[/red] {message}")
    raise typer.Exit(1)


def _done(key: str, **params: object) -> None:
    error_console.print(f"[green]✓[/green] {t(key, **params)}")


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"[bold]logolith[/bold] v{__version__}")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(
        False,
        "--version",
        "-V",
        callback=_version_callback,
        is_eager=True,
        help="Show the version and exit.",
    ),
) -> None:
    """ASCII logo sample sheets for terminal CLIs."""
    if ctx.invoked_subcommand is not None:
        return
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        console.print(ctx.get_help())
        return
    from .wizard import run

    run()


def _gather_palettes(
    project: Path | None, color: list[str], blend: list[str], palettes_file: Path | None, top: int
) -> list:
    """Las paletas pedidas, o un error que explica las cuatro maneras de darlas."""
    try:
        found = palettes_mod.gather(
            project=project,
            colors=color,
            blends=blend,
            palettes_file=palettes_file,
            top=top,
        )
    except PaletteError as exc:
        _fail(str(exc))

    if not found:
        if project:
            _fail(f"{t('cli.no_colors_detected', project=project)}\n{t('cli.ask_or_pass_color')}")
        _fail(t("cli.palettes_needed"))
    return found


# El nombre del comando es "sheet"; la función se llama distinto para no
# tapar el módulo `sheet` importado arriba.
@app.command(name="sheet")
def sheet_cmd(
    wordmark: str = typer.Argument(..., help="Logo text."),
    project: Path | None = typer.Option(
        None, "--project", "-p", help="Derive the palettes from the project's colors."
    ),
    color: list[str] = typer.Option(
        [], "--color", "-c", metavar="HEX", help="Base color for a gradient. Repeatable."
    ),
    blend: list[str] = typer.Option(
        [], "--blend", metavar="A:B", help="Gradient between two colors. Repeatable."
    ),
    palettes_file: Path | None = typer.Option(
        None, "--palettes-file", help="JSON with curated palettes {name: {ramp, note}}."
    ),
    mode: list[str] = typer.Option(
        [], "--mode", "-m", help="Gradient mode; repeatable. 'all' includes every mode."
    ),
    font: list[str] = typer.Option([], "--font", "-f", help="Limit to one font. Repeatable."),
    seed: int = typer.Option(0, "--seed", help="Seed of the 'noise' mode."),
    top: int = typer.Option(4, "--top", help="How many dominant colors to take from --project."),
    dark_to_light: bool = typer.Option(
        False, "--dark-to-light", help="Reverse the gradient: dark → light."
    ),
    no_color: bool = typer.Option(False, "--no-color", help="Simulate NO_COLOR."),
    width: int | None = typer.Option(None, "--width", help="Simulate a terminal of N columns."),
    manifest: Path | None = typer.Option(
        None,
        "--manifest",
        metavar="JSON",
        help="Write the number → variant mapping, to resolve the choice later.",
    ),
) -> None:
    """Print the font × palette × mode matrix, numbered so you can pick one."""
    found = _gather_palettes(project, color, blend, palettes_file, top)
    fonts = font or DEFAULT_FONTS

    try:
        variants = sheet.build(
            fonts, found, sheet.resolve_modes(mode), seed=seed, dark_to_light=dark_to_light
        )
    except SheetError as exc:
        _fail(str(exc))

    if len(variants) > sheet.COMFORTABLE_MAX:
        warning = t("cli.too_many_variants", count=len(variants))
        error_console.print(f"[yellow]![/yellow] {warning}")

    # El sentido de este comando es juzgar color: en un pipe no hay ANSI que
    # juzgar, y elegir así sería elegir a ciegas.
    if not sys.stdout.isatty() and not no_color:
        error_console.print(f"[yellow]![/yellow] {t('cli.not_a_terminal')}")

    out = Console(no_color=no_color, width=width)
    try:
        sheet.show(out, wordmark, variants, dark_to_light=dark_to_light)
    except FontNotFound as exc:
        _fail(str(exc))

    out.print(f"[dim]{t('cli.choose_by_number')}[/dim]")
    if manifest:
        sheet.write_manifest(manifest, wordmark, variants, dark_to_light=dark_to_light)
        out.print(f"[dim]{t('cli.manifest_written', path=manifest)}[/dim]")


@app.command()
def preview(
    wordmark: str = typer.Argument(..., help="Logo text."),
    colors: str = typer.Option(..., "--colors", help="Gradient stops separated by commas."),
    font: str = typer.Option("slant", "--font", "-f", help="pyfiglet font."),
    mode: str = typer.Option(colorize.DEFAULT_MODE, "--mode", "-m", help="Gradient mode."),
    seed: int = typer.Option(0, "--seed", help="Seed of the 'noise' mode."),
    no_color: bool = typer.Option(False, "--no-color", help="Simulate NO_COLOR."),
    width: int | None = typer.Option(None, "--width", help="Simulate a terminal of N columns."),
) -> None:
    """Render ONE specific variant, to confirm it before settling on it."""
    stops = [c.strip() for c in colors.split(",") if c.strip()]
    if not stops:
        _fail(t("cli.empty_colors"))
    try:
        logo = art.render(wordmark, font)
        text = colorize.render(logo, stops, mode, seed=seed)
    except (FontNotFound, ValueError) as exc:
        _fail(str(exc))

    out = Console(no_color=no_color, width=width)
    out.print(text, highlight=False, soft_wrap=False)

    max_w = max((len(line) for line in logo.splitlines()), default=0)
    note = t("cli.logo_width", width=max_w)
    if width:
        note += t("cli.simulated_width", width=width)
        if max_w > width:
            note += t("cli.logo_cropped")
    error_console.print(f"[dim][{note}][/dim]")


@app.command()
def gen(
    wordmark: str = typer.Argument(..., help="Logo text."),
    font: str = typer.Option("slant", "--font", "-f", help="pyfiglet font."),
    output: Path | None = typer.Option(
        None, "--output", "-o", help="Path of the .txt to version (default: stdout)."
    ),
) -> None:
    """The bare art, without color: the .txt to version in the project."""
    try:
        logo = art.render(wordmark, font)
    except FontNotFound as exc:
        _fail(str(exc))

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(logo + "\n", encoding="utf-8")
        _done("cli.logo_saved", path=output, font=font)
    else:
        print(logo)


@app.command()
def eject(
    wordmark: str | None = typer.Argument(None, help="Logo text (not needed with --manifest)."),
    output_format: EjectFormat = typer.Option(
        EjectFormat.python,
        "--format",
        help="Language of the generated file, or json for data that any language can read.",
    ),
    package: str | None = typer.Option(
        None,
        "--package",
        help="Target Python package, for importlib.resources. Required by the python format.",
    ),
    manifest: Path | None = typer.Option(None, "--manifest", help="Manifest written by 'sheet'."),
    pick: int | None = typer.Option(
        None, "--pick", help="Number of the chosen variant in the manifest."
    ),
    colors: str | None = typer.Option(
        None, "--colors", help="Stops separated by commas (without --manifest)."
    ),
    font: str | None = typer.Option(None, "--font", "-f", help="pyfiglet font."),
    mode: str | None = typer.Option(None, "--mode", "-m", help="Gradient mode."),
    seed: int = typer.Option(0, "--seed", help="Seed of the 'noise' mode."),
    resource_rel: str | None = typer.Option(
        None,
        "--resource-rel",
        help="Path of the resource relative to the target package (default: logo/logo.txt).",
    ),
    resource_out: Path | None = typer.Option(
        None, "--resource-out", help="Also write the art's .txt to this path."
    ),
    output: Path | None = typer.Option(
        None, "--output", "-o", help="Path of the generated file (default: stdout)."
    ),
    readme_out: Path | None = typer.Option(
        None, "--readme-out", help="Also write README.md with the integration guide."
    ),
    runtime: bool = typer.Option(
        False, "--runtime", help="Allow changing font and mode with logolith as an optional extra."
    ),
) -> None:
    """Generate the integration file, with the coloring already embedded."""
    to_bash = output_format is EjectFormat.bash
    span_format = SPAN_FORMATS.get(output_format)
    if output_format is not EjectFormat.python:
        python_only = {
            "--package": package is not None,
            "--resource-rel": resource_rel is not None,
            "--runtime": runtime,
        }
        used = [name for name, given in python_only.items() if given]
        if used:
            _fail(t("cli.python_only_options", options=", ".join(used), format=output_format.value))
    elif package is None:
        raise typer.BadParameter(t("cli.package_needed"), param_hint="--package")
    resource_rel = resource_rel or "logo/logo.txt"

    if manifest:
        if pick is None:
            _fail(t("cli.pick_needed"))
        try:
            manifest_wordmark, variants = sheet.read_manifest(manifest)
            variant = sheet.pick(variants, pick)
        except SheetError as exc:
            _fail(str(exc))
        wordmark = wordmark or manifest_wordmark
        font = font or variant.font
        mode = mode or variant.mode
        stops = list(variant.gradient_left_to_right)
        if variant.seed is not None:
            seed = variant.seed
    else:
        if not wordmark:
            _fail(t("cli.wordmark_needed"))
        if not colors:
            _fail(t("cli.colors_needed"))
        stops = [c.strip() for c in colors.split(",") if c.strip()]
        font = font or "slant"
        mode = mode or (bash_scaffold.MODE if to_bash else colorize.DEFAULT_MODE)

    if to_bash and mode != bash_scaffold.MODE:
        _fail(t("cli.bash_mode_only", supported=bash_scaffold.MODE, mode=mode))

    try:
        logo = art.render(wordmark, font)
        if to_bash:
            source = bash_scaffold.build_script(logo, colors=stops)
            guide = bash_scaffold.build_readme()
        elif span_format:
            lines = spans.split(logo, stops, mode, seed)
            source = span_format.build_module(lines, mode=mode, colors=stops)
            guide = span_format.build_readme()
        else:
            source = scaffold.build_module(
                logo,
                package=package,
                colors=stops,
                resource_rel=resource_rel,
                mode=mode,
                seed=seed,
                runtime=runtime,
                wordmark=wordmark,
                font=font,
            )
            guide = scaffold.build_readme(package, runtime=runtime)
        command = provenance.eject_command(
            wordmark,
            output_format=output_format.value,
            package=package,
            font=font,
            mode=mode,
            seed=seed,
            colors=stops,
            resource_rel=resource_rel,
            runtime=runtime,
            output=output,
            resource_out=resource_out,
            readme_out=readme_out,
        )
        comment = span_format.comment if span_format else "#"
        source = provenance.stamp(source, command, comment=comment)
        guide = provenance.stamp_guide(guide, output, comment=comment)
    except (FontNotFound, ValueError) as exc:
        _fail(str(exc))

    # Formatters and linters of the target project expect the same line ending everywhere.
    newline = "\n" if span_format else None
    if resource_out:
        resource_out.parent.mkdir(parents=True, exist_ok=True)
        resource_out.write_text(logo + "\n", encoding="utf-8", newline=newline)
        _done("cli.art_written", path=resource_out)

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        encoding = span_format.encoding if span_format else "utf-8"
        output.write_text(source, encoding=encoding, newline=newline)
        if span_format:
            _done("cli.file_written", path=output)
            if span_format.function:
                error_console.print(t("cli.function_next", function=span_format.function))
            else:
                error_console.print(t("cli.data_next"))
        elif to_bash:
            _done("cli.script_written", path=output)
            error_console.print(t("cli.script_next"))
        else:
            _done("cli.module_written", path=output)
            error_console.print(t("cli.module_next", resource=f"{package}/{resource_rel}"))
    if readme_out:
        readme_out.parent.mkdir(parents=True, exist_ok=True)
        readme_out.write_text(guide, encoding="utf-8", newline=newline)
        _done("cli.guide_written", path=readme_out)
    if not output and span_format:
        # These files are always UTF-8, whatever the encoding of the terminal or the pipe.
        sys.stdout.flush()
        sys.stdout.buffer.write(source.encode(span_format.encoding))
        sys.stdout.buffer.flush()
    elif not output:
        sys.stdout.write(source)
    if runtime:
        error_console.print(t("cli.runtime_next"))


@app.command()
def fonts(
    wordmark: str | None = typer.Argument(
        None, help="If given, measure how much it takes up in each font."
    ),
    all_fonts: bool = typer.Option(
        False, "--all", help="Go through pyfiglet's ~570 fonts, not only the tested ones."
    ),
    font: list[str] = typer.Option([], "--font", "-f", help="Measure only these. Repeatable."),
    tier: str | None = typer.Option(
        None,
        "--tier",
        help="Filter by tier: compact, medium, wide or oversized. Implies --all.",
    ),
    ascii_only: bool = typer.Option(
        False, "--ascii", help="Only fonts without characters outside ASCII."
    ),
    top: int | None = typer.Option(
        None,
        "--top",
        help=(
            "How many rows to show (25), or fonts per page with --preview "
            "(by default, those that fit in two rows of the terminal). 0 = all."
        ),
    ),
    preview: bool = typer.Option(
        False, "--preview", help="Draw the art of one catalog page instead of the table."
    ),
    page_number: int = typer.Option(1, "--page", help="Page to draw with --preview, from 1."),
    max_width: int = typer.Option(80, "--max", help="Maximum terminal width."),
    narrow: int = typer.Option(60, "--narrow", help="Target for narrow terminals."),
) -> None:
    """List the fonts, or measure a text in each one and recommend."""
    if tier:
        requested, tier = tier, art.parse_tier(tier)
        if tier is None:
            options = ", ".join(t(f"tier.{name}") for name in art.TIERS)
            _fail(t("cli.unknown_tier", tier=requested, options=options))

    if preview:
        if not wordmark:
            _fail(t("cli.preview_needs_text"))
        # Same list and order as the wizard, so page N is the same in both.
        console.print(f"[dim]{t('cli.measuring')}[/dim]")
        browsed = art.browse(art.classify(wordmark), tier=tier, ascii_only=ascii_only)
        if not browsed:
            console.print(f"\n[yellow]{t('cli.no_results')}[/yellow]")
            raise typer.Exit(1)
        try:
            if top is None:
                # Page size follows the terminal: two grid rows of whatever fits.
                current = sheet.grid_page(browsed, console.width, number=page_number)
            else:
                current = art.page(browsed, page_number, top)
        except ValueError as exc:
            _fail(str(exc))
        sheet.print_font_page(console, wordmark, current)
        if current.number < current.pages:
            console.print(f"[dim]{t('cli.next_page', number=current.number + 1)}[/dim]")
        return
    top = 25 if top is None else top

    if not wordmark:
        if all_fonts:
            for name in art.available_fonts():
                print(name)
            return
        console.print(f"[bold]{t('cli.tested_fonts')}[/bold]\n")
        for name in art.RECOMMENDED_FONTS:
            console.print(f"  [cyan]{name:10}[/cyan] {t(f'font.{name}')}")
        total = t("cli.fonts_total", count=len(art.available_fonts()))
        console.print(f"\n[dim]{total}[/dim]")
        return

    # Medir el catálogo entero cuesta ~2s, así que solo se recorre si lo piden.
    barrido = all_fonts or tier is not None
    candidates = list(font) or (None if barrido else DEFAULT_FONTS)
    limits = t("cli.limits", max_width=max_width, narrow=narrow)
    console.print(f'[bold]"{wordmark}"[/bold]   [dim]{limits}[/dim]')
    if barrido and not font:
        console.print(f"[dim]{t('cli.measuring')}[/dim]")

    todos = art.classify(wordmark, candidates)
    # En un barrido se ocultan las que no dibujan un logo: son las más chicas del
    # catálogo, así que encabezarían el tramo `compact`. Si la persona nombró la
    # fuente con -f, se muestra igual: pidió esa y no otra.
    descartadas = [p for p in todos if not p.is_banner] if barrido and not font else []
    perfiles = [p for p in todos if p not in descartadas]
    if tier:
        perfiles = [p for p in perfiles if p.tier == tier]
    if ascii_only:
        perfiles = [p for p in perfiles if p.ascii_only]

    if not perfiles:
        console.print(f"\n[yellow]{t('cli.no_results')}[/yellow]")
        raise typer.Exit(1)

    mostradas = perfiles if top <= 0 else perfiles[:top]
    console.print()
    table = Table(box=box.SIMPLE, pad_edge=False)
    table.add_column(t("cli.column_font"))
    table.add_column(t("cli.column_width"), justify="right")
    table.add_column(t("cli.column_height"), justify="right")
    table.add_column(t("cli.column_tier"))
    table.add_column("ascii", justify="center")
    table.add_column("logo", justify="center")
    for perfil in mostradas:
        color = "red" if not perfil.usable else "green" if perfil.width <= narrow else "yellow"
        table.add_row(
            perfil.name,
            str(perfil.width),
            f"[red]{perfil.height}[/red]" if perfil.too_tall else str(perfil.height),
            f"[{color}]{t(f'tier.{perfil.tier}')}[/{color}]",
            t("cli.yes") if perfil.ascii_only else f"[dim]{t('cli.no')}[/dim]",
            t("cli.yes") if perfil.is_banner else f"[red]{t('cli.no').upper()}[/red]",
        )
    console.print(table)

    if len(mostradas) < len(perfiles):
        shown = t("cli.shown_of", shown=len(mostradas), total=len(perfiles))
        console.print(f"[dim]{shown}[/dim]")

    if barrido:
        reparto = Counter(p.tier for p in todos)
        resumen = " · ".join(
            f"{reparto[name]} {t(f'tier.{name}')}" for name in art.TIERS if reparto[name]
        )
        usables = sum(1 for p in todos if p.usable)
        measured = t("cli.measured", count=len(todos), summary=resumen)
        console.print(f"\n[dim]{measured}[/dim]")
        usable = t("cli.usable", count=usables, max_width=max_width, max_height=art.MAX_HEIGHT)
        console.print(f"[dim]{usable}[/dim]")
        if descartadas:
            nombres = ", ".join(p.name for p in descartadas[:4])
            hidden = t("cli.hidden", count=len(descartadas), names=nombres)
            console.print(f"[dim]{hidden}[/dim]")

    # Ya están medidas: recomendar sobre los perfiles evita un segundo barrido.
    choice, why = art.recommend_from(perfiles, max_width, narrow)
    console.print()
    if choice:
        console.print(t("cli.recommendation", font=choice, why=why))
    else:
        console.print(f"→ {why}")


@app.command()
def palette(
    project: Path = typer.Argument(..., help="Root path of the project to inspect."),
    top: int = typer.Option(8, "--top", help="How many colors to rank."),
) -> None:
    """Which colors a project already uses, so the logo inherits its identity."""
    try:
        counter = palettes_mod.collect(project) if project.is_dir() else None
    except OSError as exc:
        _fail(str(exc))
    if counter is None:
        _fail(t("palette.not_a_directory", path=project))
    if not counter:
        console.print(t("cli.no_colors_detected", project=project))
        console.print(f"[dim]{t('cli.ask_palette')}[/dim]")
        return

    ranked = counter.most_common(top)
    detected = t("cli.colors_detected", project=project)
    console.print(f"[bold]{detected}[/bold] [dim](top {top})[/dim]\n")
    for color, hits in ranked:
        console.print(f"  [{color}]████[/{color}]  {color}  [dim]×{hits}[/dim]")

    base = ranked[0][0]
    dark, mid, light = palettes_mod.gradient_from(base)
    ramp = f"[{dark}]{dark}[/{dark}] → [{mid}]{mid}[/{mid}] → [{light}]{light}[/{light}]"
    console.print("\n" + t("cli.dominant_color", color=f"[bold]{base}[/bold]"))
    console.print(t("cli.suggested_ramp", ramp=ramp))
    console.print(f'\n[dim]{t("cli.try_it")}[/dim]  logolith sheet "mi-cli" --color {base}')
    console.print(f"[dim]{t('cli.palette_is_a_suggestion')}[/dim]")


@app.command()
def modes() -> None:
    """The available gradient modes."""
    table = Table(
        box=box.SIMPLE,
        pad_edge=False,
        title=t("cli.modes_title"),
        title_justify="left",
        title_style="bold",
    )
    table.add_column(t("cli.column_mode"), style="cyan", no_wrap=True)
    table.add_column(t("cli.column_mode_effect"))
    for name, description in colorize.describe():
        if name == colorize.DEFAULT_MODE:
            description += f"  [dim]{t('cli.default_mark')}[/dim]"
        table.add_row(name, description)
    console.print(table)
    console.print(f"\n[dim]{t('cli.modes_repeatable')}[/dim]")


@app.command()
def language(
    value: InterfaceLanguage | None = typer.Argument(None, help="Language to save."),
) -> None:
    """Show or change the interface language."""
    if value is not None:
        try:
            path = settings.save_language(value.value)
        except (OSError, UnicodeDecodeError) as exc:
            _fail(t("language.not_saved", error=exc))
        i18n.set_language(value.value)
        # Already in the new language, unless the variable prevents it.
        _done("language.changed", name=i18n.LANGUAGES[value.value], path=path)
        if i18n.language_override() not in (None, value.value):
            warning = t("language.override_wins", variable=i18n.OVERRIDE_VARIABLE)
            error_console.print(f"[yellow]![/yellow] {warning}")
        return

    code = i18n.current_language()
    console.print(t("language.current", name=i18n.LANGUAGES[code], code=code))
    codes = "|".join(i18n.LANGUAGES)
    if i18n.language_override():
        source = t("language.from_variable", variable=i18n.OVERRIDE_VARIABLE)
    elif settings.saved_language():
        source = t("language.from_file", path=settings.config_path())
    elif i18n.system_language():
        source = t("language.from_system", codes=codes)
    else:
        source = t("language.from_default", codes=codes)
    console.print(f"[dim]{source}[/dim]")


_SKILL_PROJECT = typer.Option(False, "--project", help="The skill of one project.")
_SKILL_USER = typer.Option(False, "--user", help="The skill of your user, for every project.")
_SKILL_PATH = typer.Option(None, "--path", help="Project folder. Defaults to the current one.")
_SKILL_AGENT = typer.Option(
    skillinstall.DEFAULT_AGENT, "--agent", help="Agent that will read the skill."
)


def _change_skill(
    change: Callable[..., skillinstall.SkillResult],
    project: bool,
    user: bool,
    path: Path | None,
    agent: Agent,
    force: bool,
) -> None:
    if project == user:
        _fail(t("skill.scope_needed"))
    if user and path is not None:
        _fail(t("skill.path_needs_project"))
    try:
        result = change("project" if project else "user", path, Agent(agent).value, force=force)
    except skillinstall.SkillError as exc:
        _fail(str(exc))
    _done(f"skill.{result.action}", path=result.path)
    for warning in result.warnings:
        error_console.print(f"[yellow]![/yellow] {warning}")


@skill_app.command("install")
def skill_install(
    project: bool = _SKILL_PROJECT,
    user: bool = _SKILL_USER,
    path: Path | None = _SKILL_PATH,
    agent: Agent = _SKILL_AGENT,
    force: bool = typer.Option(False, "--force", help="Replace a skill edited by hand."),
) -> None:
    """Copy the skill to a project or to your user."""
    _change_skill(skillinstall.install, project, user, path, agent, force)


@skill_app.command("remove")
def skill_remove(
    project: bool = _SKILL_PROJECT,
    user: bool = _SKILL_USER,
    path: Path | None = _SKILL_PATH,
    agent: Agent = _SKILL_AGENT,
    force: bool = typer.Option(False, "--force", help="Remove a skill edited by hand."),
) -> None:
    """Remove the installed skill."""
    _change_skill(skillinstall.remove, project, user, path, agent, force)


@skill_app.command("status")
def skill_status(path: Path | None = _SKILL_PATH, agent: Agent = _SKILL_AGENT) -> None:
    """Show the state of the skill for your user and for the project."""
    name = Agent(agent).value
    for scope in skillinstall.SCOPES:
        folder = path if scope == "project" else None
        try:
            state = skillinstall.skill_state(scope, folder, name)
            location = skillinstall.skill_dir(scope, folder, name)
        except skillinstall.SkillError as exc:
            _fail(str(exc))
        line = t(
            "skill.status_line",
            scope=t(f"skill.scope_{scope}"),
            state=t(f"skill.state_{state}"),
            path=location,
        )
        console.print(line, soft_wrap=True)


@skill_app.command("path")
def skill_path() -> None:
    """Show where the packaged skill is."""
    print(skillinstall.packaged_skill_dir())
