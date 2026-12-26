"""Selective loading to measure the PyFiglet 1.0.4 catalog."""

from __future__ import annotations

import base64
import hashlib
import re
from collections.abc import Iterator
from functools import lru_cache
from importlib.metadata import files
from pathlib import Path

import pyfiglet

_FONT_DIR = Path(pyfiglet.__file__).parent / "fonts"
_FIXED = (*range(32, 127), *map(ord, "ÄÖÜäöüß"))


@lru_cache(maxsize=1)
def _bundled() -> dict[str, str]:
    # PyFiglet also installs user fonts in its own directory.
    return {
        entry.name: entry.hash.value
        for entry in files("pyfiglet") or ()
        if entry.parent.as_posix() == "pyfiglet/fonts"
        and entry.suffix in {".flf", ".tlf"}
        and entry.hash
        and entry.hash.mode == "sha256"
    }


@lru_cache(maxsize=32)
def _end_marker(marker: str) -> re.Pattern[str]:
    return re.compile(re.escape(marker) + r"{1,2}\s*$")


def _glyphs(
    data: str, start: int, height: int, wanted: set[int]
) -> Iterator[tuple[int, list[str]]]:
    # In the original 1.0.4 fonts no extended code redefines printable ASCII.
    # The catalog test compares that block with PyFiglet.
    printable = all(32 <= code < 127 for code in wanted)
    ascii_end = start + 95 * height
    lines = data.split("\n", ascii_end) if printable else data.splitlines()
    count = 95 if printable or len(lines) == ascii_end else len(_FIXED)
    end = start + count * height
    if len(lines) < end:
        raise ValueError("Incomplete font")
    for index, code in enumerate(_FIXED[:count]):
        if code in wanted:
            offset = start + index * height
            yield code, lines[offset : offset + height]

    if printable:
        return
    # Hexadecimal codes can add or replace glyphs.
    while end < len(lines):
        tag = lines[end].lstrip()
        end += 1
        if tag.startswith(("0x", "0X")):
            code = int(tag.partition(" ")[0], 16)
            if code in wanted:
                yield code, lines[end : end + height]
            end += height
    if end > len(lines):
        raise ValueError("Incomplete glyph")


class _SubsetFont(pyfiglet.FigletFont):
    def __init__(self, font: str, text: str):
        self.wanted = set(map(ord, text))
        super().__init__(font)

    @classmethod
    def preloadFont(cls, font: str) -> str:
        for extension in ("tlf", "flf"):
            path = _FONT_DIR / f"{font}.{extension}"
            if path.is_file():
                expected = _bundled().get(path.name)
                data = path.read_bytes()
                digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=")
                if digest.decode("ascii") != expected:
                    break
                if data.startswith(b"PK"):
                    return super().preloadFont(font)
                return data.decode("utf-8", "replace")
        raise ValueError("Not a bundled font")

    def loadFont(self) -> None:
        # PyFiglet treats these Unicode separators as spaces inside the drawing.
        data = self.data.replace("\x85", " ").replace("\u2028", " ").replace("\u2029", " ")
        header = data[: data.index("\n")]
        if not self.reMagicNumber.match(header):
            raise ValueError("Invalid font header")
        fields = header[5:].split()
        self.hardBlank = fields[0]
        self.height, _, _, layout, comments = map(int, fields[1:6])
        if self.height <= 0 or comments < 0:
            raise ValueError("Invalid font size")
        self.printDirection = int(fields[6]) if len(fields) > 6 else None
        if len(fields) > 7:
            self.smushMode = int(fields[7])
        elif layout > 0:
            self.smushMode = (layout & 31) | 128
        else:
            self.smushMode = 64 if layout == 0 else 0

        for code, rows in _glyphs(data, comments + 1, self.height, self.wanted):
            match = self.reEndMarker.search(rows[0])
            if not match:
                raise ValueError("Missing end marker")
            marker = _end_marker(match[1])
            glyph = [marker.sub("", row) for row in rows]
            width = max(map(len, glyph))
            if width or code == 32:
                self.chars[code] = glyph
                self.width[code] = width


class _CatalogFiglet(pyfiglet.Figlet):
    def __init__(self, text: str, font: str, width: int):
        self.text = text
        super().__init__(font=font, width=width, justify="left")

    def setFont(self, **kwargs: str) -> None:
        self.Font = _SubsetFont(kwargs.get("font", self.font), self.text)


def measure_art(text: str, font: str, width: int) -> str | None:
    """Delegate composition to PyFiglet. None requests the full reader."""
    if getattr(pyfiglet, "__version__", None) != "1.0.4" or Path(font).name != font:
        return None
    try:
        return _CatalogFiglet(text, font, width).renderText(text)
    except Exception:
        # A failure in the shortcut must never hide a font that PyFiglet can render.
        return None
