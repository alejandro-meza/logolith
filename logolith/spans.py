"""The colored art as plain data, for the exports that cannot embed Python.

Porting the gradient modes to every language would create one more algorithm per
language, each free to drift from the sample sheet. So the colors are resolved here,
with `colorize`, and the exported files only carry the result.
"""

from __future__ import annotations

import re
from functools import cache
from itertools import groupby
from typing import NamedTuple

from rich.cells import cell_len
from rich.color import Color, ColorSystem

from . import colorize
from .i18n import t


class Span(NamedTuple):
    """Consecutive characters that share a color."""

    text: str
    rgb: tuple[int, int, int]
    #: The closest color of the 256-color palette, as Rich converts it.
    ansi256: int


@cache
def _resolve(style: str) -> tuple[tuple[int, int, int], int]:
    color = Color.parse(style.removeprefix("bold "))
    red, green, blue = color.get_truecolor()
    return (red, green, blue), color.downgrade(ColorSystem.EIGHT_BIT).number


def split(logo: str, colors: list[str], mode: str, seed: int = 0) -> list[list[Span]]:
    """The lines of the art, each one as spans with the color the sample sheet shows."""
    if not colors:
        raise ValueError(t("palette.empty"))
    for color in colors:
        # Rich also takes names such as "default", which have no fixed RGB value.
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValueError(t("palette.invalid_color", color=color))
    if not logo.strip():
        raise ValueError(t("scaffold.blank"))
    text = colorize.render(logo, colors, mode, seed)
    styles = [""] * len(text.plain)
    for span in text.spans:
        styles[span.start : span.end] = [str(span.style)] * (span.end - span.start)

    lines: list[list[Span]] = []
    offset = 0
    for line in text.plain.split("\n"):
        resolved = map(_resolve, styles[offset : offset + len(line)])
        characters = zip(line, resolved, strict=True)
        lines.append(
            [
                Span("".join(char for char, _ in group), *color)
                for color, group in groupby(characters, key=lambda pair: pair[1])
            ]
        )
        offset += len(line) + 1
    return lines


def width(lines: list[list[Span]]) -> int:
    """How many terminal columns the art takes up. Some characters take up two."""
    return max((cell_len("".join(span.text for span in line)) for line in lines), default=0)
