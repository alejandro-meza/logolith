"""La hoja de contactos: la matriz fuente × paleta × modo, numerada para elegir.

Es el corazón de logolith. Mirar una combinación por vez no permite comparar: lo
que se ve bien solo se sabe al lado de lo que se ve mal. Esto imprime todas las
variantes juntas y numeradas, para que la respuesta sea "la 7".

Está pensado para que lo corra una PERSONA en su terminal. Un agente no ve ANSI y
su shell no suele ser una TTY real, así que evaluar color desde ahí es elegir a
ciegas. Por eso existe el manifiesto: el agente arma el comando, la persona lo
corre y responde un número, y el agente resuelve ese número contra el JSON.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from . import art, colorize
from .i18n import plural, t
from .palettes import Palette


class SheetError(Exception):
    """Problema al construir o leer una hoja de variantes."""


#: Más que esto en pantalla deja de ser comparable: hay que scrollear y se pierde
#: el lado a lado, que es todo el punto.
COMFORTABLE_MAX = 24


@dataclass(frozen=True)
class Variant:
    """Una celda de la matriz, con todo lo necesario para reproducirla."""

    n: int
    font: str
    palette: str
    mode: str
    seed: int | None
    ramp: dict[str, str]
    gradient_left_to_right: list[str]
    note: str = ""

    @property
    def label(self) -> str:
        return f"{self.font} · {self.palette} · {self.mode}"


def build(
    fonts: list[str],
    palettes: list[Palette],
    modes: list[str],
    *,
    seed: int = 0,
    dark_to_light: bool = False,
) -> list[Variant]:
    """Arma la matriz sin renderizar nada. Puro dato, fácil de testear."""
    if not fonts:
        raise SheetError(t("sheet.no_fonts"))
    if not palettes:
        raise SheetError(t("sheet.no_palettes"))
    unknown = [m for m in modes if m not in colorize.MODES]
    if unknown:
        raise SheetError(
            t("sheet.unknown_modes", modes=", ".join(unknown), options=", ".join(colorize.MODES))
        )

    variants, n = [], 0
    for font in fonts:
        for palette in palettes:
            dark, mid, light = palette.ramp
            for mode in modes:
                n += 1
                variants.append(
                    Variant(
                        n=n,
                        font=font,
                        palette=palette.name,
                        mode=mode,
                        seed=seed if mode == "noise" else None,
                        ramp={"dark": dark, "mid": mid, "light": light},
                        gradient_left_to_right=palette.ordered(dark_to_light),
                        note=palette.note,
                    )
                )
    return variants


def resolve_modes(requested: list[str]) -> list[str]:
    """'all' se expande a todos los modos; vacío cae al default."""
    if "all" in requested:
        return list(colorize.MODES)
    return requested or [colorize.DEFAULT_MODE]


def show(console, wordmark: str, variants: list[Variant], *, dark_to_light: bool = False) -> None:
    """Imprime la matriz agrupada por fuente, con su número delante."""
    modes_used = {v.mode for v in variants}
    fonts_used = [v.font for v in variants]
    palettes_used = {v.palette for v in variants}

    current_font = None
    for variant in variants:
        if variant.font != current_font:
            current_font = variant.font
            logo = art.render(wordmark, current_font)
            width = max((len(line) for line in logo.splitlines()), default=0)
            console.rule(f"[bold]{current_font}[/bold]  ·  {width} cols", style="dim")

        label = f"[bold]{variant.palette}[/bold]"
        if len(modes_used) > 1:
            label += f" [cyan]{variant.mode}[/cyan]"
        suffix = f" [dim]— {variant.note}[/dim]" if variant.note else ""
        console.print(f"[dim]({variant.n:2d})[/dim] {label}{suffix}")
        console.print(
            colorize.render(
                logo, variant.gradient_left_to_right, variant.mode, seed=variant.seed or 0
            ),
            highlight=False,
            soft_wrap=False,
        )
        console.print()

    summary = t(
        "sheet.summary",
        variants=plural("sheet.variants", len(variants)),
        fonts=plural("sheet.fonts", len(set(fonts_used))),
        palettes=plural("sheet.palettes", len(palettes_used)),
        modes=plural("sheet.modes", len(modes_used)),
        direction=t("sheet.dark_to_light" if dark_to_light else "sheet.light_to_dark"),
    )
    console.print(f"[dim]{summary}[/dim]")


def write_manifest(
    path: Path, wordmark: str, variants: list[Variant], *, dark_to_light: bool = False
) -> None:
    """Deja el mapeo número → variante para que otro proceso resuelva la elección."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "wordmark": wordmark,
                "dark_to_light": dark_to_light,
                "variants": [asdict(v) for v in variants],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def read_manifest(path: Path) -> tuple[str, list[Variant]]:
    """Relee un manifiesto escrito por `write_manifest`."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SheetError(t("manifest.missing", path=path)) from exc
    except json.JSONDecodeError as exc:
        raise SheetError(t("manifest.invalid_json", path=path, error=exc)) from exc
    try:
        return data["wordmark"], [Variant(**v) for v in data["variants"]]
    except (KeyError, TypeError) as exc:
        raise SheetError(t("manifest.wrong_shape", path=path)) from exc


def pick(variants: list[Variant], n: int) -> Variant:
    """La variante número n, o un error que dice el rango válido."""
    for variant in variants:
        if variant.n == n:
            return variant
    raise SheetError(t("manifest.no_variant", n=n, count=len(variants)))


#: Columns between two fonts on the same row of a browse page.
FONT_GRID_GAP = 4


#: Grid rows per page when the page size comes from the terminal width.
FONT_GRID_ROWS = 2


def _font_header(position: int, profile):
    from rich.text import Text

    header = Text()
    header.append(str(position), style="bold")
    if profile.name in art.RECOMMENDED_FONTS:
        header.append(" ★", style="yellow")
    header.append(f" {profile.name}", style="cyan")
    header.append(f" · {profile.width}×{profile.height}", style="dim")
    return header


def _cell_width(position: int, profile) -> int:
    """Width of a font's cell, known from its profile without rendering the art."""
    return max(_font_header(position, profile).cell_len, profile.width)


def _font_cell(wordmark: str, position: int, profile) -> tuple[int, list]:
    """One grid cell: the numbered header over the art, and the cell's width."""
    from rich.text import Text

    art_lines = [Text(line) for line in art.render(wordmark, profile.name).splitlines()]
    return _cell_width(position, profile), [_font_header(position, profile), *art_lines]


def grid_page_starts(
    items: list, width: int, rows: int = FONT_GRID_ROWS, offset: int = 0
) -> list[int]:
    """0-based index where each page starts, when a page is `rows` grid rows of `width`.

    Pages hold as many fonts as fit: a wide terminal gets more per page, a narrow
    one fewer. The same width always gives the same pages, so the wizard and
    `fonts --preview` agree on them. `offset` is the position of `items[0]` in
    the whole list, because the numbered header is part of each cell's width.
    """
    starts = [0]
    rows_used, used = 1, 0
    for index, profile in enumerate(items):
        cell = _cell_width(offset + index + 1, profile)
        if used and used + FONT_GRID_GAP + cell > width:
            rows_used += 1
            used = 0
            if rows_used > rows:
                starts.append(index)
                rows_used = 1
        used = cell if not used else used + FONT_GRID_GAP + cell
    return starts


def grid_page(
    items: list, width: int, *, rows: int = FONT_GRID_ROWS, number=None, anchor: int = 0
) -> art.Page:
    """A page of `rows` grid rows: by `number` (1-based), or starting at index `anchor`.

    By anchor, the page starts exactly there and fills forward. That is what the
    wizard uses, so widening or narrowing the terminal between pages never
    repeats or skips a font; the page number shown is the one of the regular
    layout that holds the anchor. Raises ValueError for a number out of range.
    """
    starts = grid_page_starts(items, width, rows)
    pages = len(starts)
    if number is not None:
        if not 1 <= number <= pages:
            raise ValueError(t("art.page_out_of_range", number=number, pages=pages))
        anchor = starts[number - 1]
    anchor = min(max(anchor, 0), max(len(items) - 1, 0))
    following = grid_page_starts(items[anchor:], width, rows, offset=anchor)
    end = anchor + following[1] if len(following) > 1 else len(items)
    # Pages fully before the anchor, plus this one. After a resize the anchor may
    # fall inside a regular page; it still counts as the next one, never a repeat.
    shown = number if number is not None else sum(1 for start in starts if start < anchor) + 1
    # Keep "is there a next page" true to the content, not to the regular layout.
    pages = shown if end == len(items) else max(pages, shown + 1)
    return art.Page(items[anchor:end], shown, pages, len(items), anchor + 1)


def previous_grid_start(items: list, width: int, anchor: int, rows: int = FONT_GRID_ROWS) -> int:
    """Where the page before the one starting at `anchor` starts, at this width."""
    before = grid_page_starts(items[:anchor], width, rows)
    return before[-1] if anchor else 0


def _grid_rows(cells: list, width: int) -> list[list]:
    """Pack cells left to right, starting a new row when the next one does not fit."""
    rows: list[list] = []
    row: list = []
    used = 0
    for cell in cells:
        needed = cell[0] if not row else used + FONT_GRID_GAP + cell[0]
        if row and needed > width:
            rows.append(row)
            row, needed = [], cell[0]
        row.append(cell)
        used = needed
    if row:
        rows.append(row)
    return rows


def print_font_page(console, wordmark: str, current: art.Page) -> None:
    """Draw one browse page as a grid: rows first, as many fonts per row as fit.

    Shared by the wizard and `fonts --preview` so both show the same thing for
    the same page; positions still read left to right, top to bottom. Previews are
    uncolored on purpose: this step decides the silhouette, and the color comes
    later. Art keeps its trailing spaces inside the row so columns stay aligned.
    """
    from rich.text import Text

    console.rule(
        t("sheet.font_page", number=current.number, pages=current.pages, total=current.total),
        style="dim",
    )
    cells = [
        _font_cell(wordmark, position, profile)
        for position, profile in enumerate(current.items, start=current.start)
    ]
    for row in _grid_rows(cells, console.width):
        for i in range(max(len(lines) for _, lines in row)):
            line = Text()
            for j, (cell_width, lines) in enumerate(row):
                if j:
                    line.append(" " * FONT_GRID_GAP)
                segment = lines[i].copy() if i < len(lines) else Text()
                segment.pad_right(cell_width - segment.cell_len)
                line.append_text(segment)
            line.rstrip()
            console.print(line, no_wrap=True, overflow="ignore", crop=True, highlight=False)
        console.print()
