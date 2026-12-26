"""De dónde salen los colores. Nunca de acá adentro.

Logolith no trae una paleta propia a propósito: el color de un logo es branding
del proyecto que lo va a usar. Un default lindo se termina copiando sin pensar y
todos los CLIs del mundo quedan del mismo azul. Así que hay cuatro maneras de
decir qué colores usar, y ninguna es "los míos":

    from_project  los colores que el proyecto YA usa, rankeados por frecuencia
    from_colors   un hex explícito, del que se deriva la rampa oscuro→claro
    from_blends   dos colores del proyecto mezclados, con su punto medio real
    from_file     paletas curadas a mano, cada una con su nota de significado
"""

from __future__ import annotations

import colorsys
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .colorize import _lerp
from .i18n import t


class PaletteError(Exception):
    """Entrada de paleta inválida. La CLI la traduce a un mensaje limpio."""


@dataclass(frozen=True)
class Palette:
    """Una rampa de tres paradas con su procedencia.

    `note` no es decoración: dice de dónde salió el color, que es lo que permite
    justificar la elección después ("detectado ×47" pesa distinto que "lo puse yo").
    """

    name: str
    ramp: list[str] = field(default_factory=list)
    note: str = ""

    def ordered(self, dark_to_light: bool = False) -> list[str]:
        """La rampa en el sentido del gradiente: por defecto claro → oscuro."""
        dark, mid, light = self.ramp
        return [dark, mid, light] if dark_to_light else [light, mid, dark]


# --- detección en el proyecto destino -------------------------------------------

#: Nombres de color de Rich frecuentes → hex representativo.
NAMED = {
    "red": "#cc0000",
    "green": "#008000",
    "blue": "#0000cc",
    "cyan": "#00aaaa",
    "magenta": "#aa00aa",
    "yellow": "#cccc00",
    "white": "#eeeeee",
    "orange": "#ffa500",
    "orange1": "#ff8700",
    "orange3": "#d75f00",
    "gold": "#ffd700",
    "gold1": "#ffd700",
    "purple": "#800080",
    "bright_green": "#00cc00",
    "bright_red": "#ff3333",
    "bright_blue": "#5f5fff",
    "bright_cyan": "#33dddd",
    "bright_magenta": "#ff33ff",
    "bright_yellow": "#ffff33",
    "deep_pink": "#ff1493",
    "turquoise2": "#00d7d7",
}

HEX_RE = re.compile(r"#[0-9a-fA-F]{6}\b")
MARKUP_RE = re.compile(r"\[([a-z_0-9 ]+)\]")  # [green], [bold cyan]
STYLE_RE = re.compile(r"""(?:style\s*=|fg:)\s*["']?([^"'\)\],]+)""")  # style="bold green"

EXTS = {".py", ".toml", ".cfg", ".ini", ".yaml", ".yml", ".json", ".js", ".ts", ".css", ".md"}
SKIP_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "node_modules",
    ".pytest_cache",
    "dist",
    "build",
    ".mypy_cache",
    # Directorios de agentes: traen skills y plantillas de terceros, cuyos colores
    # de ejemplo contaminarían la detección con branding que no es del proyecto.
    ".claude",
    ".codex",
    ".kimi",
    ".gemini",
    ".cursor",
}


def _iter_files(root: Path):
    for path in root.rglob("*"):
        if (
            path.is_file()
            and path.suffix.lower() in EXTS
            and not any(part in SKIP_DIRS for part in path.parts)
        ):
            yield path


def _tokens_from_context(text: str):
    """Tokens que aparecen en contexto de color (markup/style/fg), no texto suelto.

    Las etiquetas de cierre no cuentan: `[green]ok[/green]` es UN uso del verde, y
    contarlo dos veces inflaría el markup de Rich al doble frente a los hex sueltos,
    torciendo el ranking de colores dominantes.
    """
    for match in MARKUP_RE.finditer(text):
        yield from match.group(1).split()
    for match in STYLE_RE.finditer(text):
        yield from match.group(1).split()


def collect(root: Path) -> Counter:
    """Cuenta los colores que el proyecto ya usa, por frecuencia."""
    counter: Counter = Counter()
    for path in _iter_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for match in HEX_RE.finditer(text):
            counter[match.group(0).lower()] += 1
        for token in _tokens_from_context(text):
            token = token.lower().strip()
            if token in NAMED:
                counter[NAMED[token]] += 1
            elif HEX_RE.fullmatch(token):
                counter[token] += 1
    return counter


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_to_hex(r: float, g: float, b: float) -> str:
    clamp = lambda v: max(0, min(255, round(v)))  # noqa: E731
    return f"#{clamp(r):02x}{clamp(g):02x}{clamp(b):02x}"


def gradient_from(base_hex: str) -> list[str]:
    """Deriva (oscuro, medio, claro) variando la luminosidad del color base.

    Varía L en HLS y deja H y S quietos: así las tres paradas siguen siendo
    reconociblemente el mismo color del proyecto, más claro o más oscuro.
    """
    try:
        r, g, b = (c / 255 for c in _hex_to_rgb(base_hex))
    except (ValueError, IndexError) as exc:
        raise PaletteError(t("palette.invalid_color", color=base_hex)) from exc

    hue, lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    if saturation < 0.08:  # gris o casi: no hay tono que preservar, spread fijo
        levels = [0.30, 0.52, 0.78]
    else:
        # Banda central con aire a ambos lados; garantiza oscuro < medio < claro.
        mid = min(0.60, max(0.30, lightness))
        levels = [max(0.15, mid * 0.6), mid, mid + (0.85 - mid) * 0.55]
    return [
        _rgb_to_hex(*(v * 255 for v in colorsys.hls_to_rgb(hue, level, saturation)))
        for level in levels
    ]


# --- las cuatro fuentes ---------------------------------------------------------


def from_project(project: Path, top: int = 4) -> list[Palette]:
    """Una paleta por cada color dominante del proyecto destino."""
    if not project.is_dir():
        raise PaletteError(t("palette.not_a_directory", path=project))
    counter = collect(project)
    return [
        Palette(color, gradient_from(color), t("palette.note_detected", hits=hits))
        for color, hits in counter.most_common(top)
        if color.startswith("#")
    ]


def from_colors(colors: list[str]) -> list[Palette]:
    """Un gradiente de tono por cada color base pasado a mano."""
    return [Palette(c, gradient_from(c), t("palette.note_given")) for c in colors]


def from_blends(specs: list[str]) -> list[Palette]:
    """Gradiente entre dos colores distintos: no varía el tono, varía el color.

    `gradient_from` deriva una rampa de UN color. Esto es lo otro: dos colores que
    el proyecto ya usa, con su punto medio real interpolado en RGB.
    """
    palettes = []
    for spec in specs:
        if ":" not in spec:
            raise PaletteError(t("palette.blend_format", spec=spec))
        a, b = (part.strip() for part in spec.split(":", 1))
        try:
            mid = _lerp(a, b, 0.5)
        except (ValueError, IndexError) as exc:
            raise PaletteError(t("palette.blend_invalid", spec=spec)) from exc
        palettes.append(Palette(f"{a}→{b}", [a, mid, b], t("palette.note_blend")))
    return palettes


def from_file(path: Path) -> list[Palette]:
    """Paletas curadas a mano, cada una con su nota de significado.

    Formato: {"nombre": {"ramp": ["#oscuro", "#medio", "#claro"], "note": "..."}}
    También acepta la lista pelada como valor, sin nota.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise PaletteError(t("palette.file_missing", path=path)) from exc
    except json.JSONDecodeError as exc:
        raise PaletteError(t("palette.file_invalid_json", path=path, error=exc)) from exc
    if not isinstance(data, dict):
        raise PaletteError(t("palette.file_not_object", path=path))

    palettes = []
    for name, spec in data.items():
        if isinstance(spec, list):
            ramp, note = spec, ""
        elif isinstance(spec, dict):
            ramp, note = spec.get("ramp", []), spec.get("note", "")
        else:
            raise PaletteError(t("palette.entry_type", name=name))
        if len(ramp) != 3:
            raise PaletteError(t("palette.entry_length", name=name, count=len(ramp)))
        palettes.append(Palette(name, list(ramp), note))
    return palettes


def gather(
    *,
    project: Path | None = None,
    colors: list[str] | None = None,
    blends: list[str] | None = None,
    palettes_file: Path | None = None,
    top: int = 4,
) -> list[Palette]:
    """Junta todas las fuentes indicadas, sin repetir nombres.

    El orden es deliberado: lo curado a mano primero, lo detectado al final, para
    que si un nombre coincide gane la decisión explícita sobre la heurística.
    """
    found: list[Palette] = []
    if palettes_file:
        found += from_file(palettes_file)
    if blends:
        found += from_blends(blends)
    if colors:
        found += from_colors(colors)
    if project:
        found += from_project(project, top)

    seen, unique = set(), []
    for palette in found:
        if palette.name not in seen:
            seen.add(palette.name)
            unique.append(palette)
    return unique
