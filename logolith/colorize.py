"""Modos de coloreado. Única definición para todo el paquete.

`sheet` los usa para mostrar la matriz y `scaffold` incrusta el código fuente del
modo elegido en el módulo que genera. Por eso cada modo es una función
autocontenida —sin imports del resto del paquete—: lo que se ve en la matriz es
literalmente la función que va a correr en el CLI destino. Si el coloreado
estuviera duplicado, la matriz podría mostrar una cosa y el CLI generado otra.

Todos colorean carácter por carácter con `Text.append`: envolver el bloque entero
en un solo estilo daría un logo monocromo, que es justo lo que no se quiere.

Modos:
    zones       tres bandas fijas: izquierda / centro / derecha (el clásico)
    horizontal  gradiente continuo a lo ancho; con dos colores distintos es un
                degradé de color real, no solo de tono
    vertical    gradiente continuo línea a línea, de arriba hacia abajo
    diagonal    gradiente en diagonal, (x + y) normalizado
    noise       cada carácter toma un tono al azar de la rampa; `seed` lo hace
                reproducible, condición para poder versionarlo
"""

from __future__ import annotations

from .i18n import t as _t

# --- helpers de color (autocontenidos: el scaffold los incrusta junto al modo) ---


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, r)):02x}{max(0, min(255, g)):02x}{max(0, min(255, b)):02x}"


def _lerp(color_a: str, color_b: str, t: float) -> str:
    """Blend two hex colors, with t in [0, 1]."""
    ra, ga, ba = _hex_to_rgb(color_a)
    rb, gb, bb = _hex_to_rgb(color_b)
    return _rgb_to_hex(
        round(ra + (rb - ra) * t),
        round(ga + (gb - ga) * t),
        round(ba + (bb - ba) * t),
    )


def _ramp_at(colors: list[str], t: float) -> str:
    """Color at position t of a ramp with N evenly spaced stops."""
    if len(colors) == 1:
        return colors[0]
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    span = 1.0 / (len(colors) - 1)
    i = min(int(t / span), len(colors) - 2)
    return _lerp(colors[i], colors[i + 1], (t - i * span) / span)


# --- modos ---------------------------------------------------------------------


def zones(logo: str, colors: list[str]):
    """Three fixed bands: left, center (8 columns), right."""
    from rich.text import Text

    primary, separator, accent = colors[0], colors[len(colors) // 2], colors[-1]
    text = Text(no_wrap=True, overflow="ignore")
    lines = logo.splitlines()
    for i, line in enumerate(lines):
        center = len(line) // 2
        half = 4
        left_end = max(0, center - half)
        right_start = min(len(line), center + half)
        for pos, char in enumerate(line):
            if left_end <= pos < right_start:
                style = f"bold {separator}"
            elif pos < left_end:
                style = f"bold {primary}"
            else:
                style = f"bold {accent}"
            text.append(char, style=style)
        if i < len(lines) - 1:
            text.append("\n")
    return text


def horizontal(logo: str, colors: list[str]):
    """Continuous gradient across the width: each column interpolates the ramp."""
    from rich.text import Text

    text = Text(no_wrap=True, overflow="ignore")
    lines = logo.splitlines()
    width = max((len(line) for line in lines), default=1)
    for i, line in enumerate(lines):
        for pos, char in enumerate(line):
            t = pos / max(width - 1, 1)
            text.append(char, style=f"bold {_ramp_at(colors, t)}")
        if i < len(lines) - 1:
            text.append("\n")
    return text


def vertical(logo: str, colors: list[str]):
    """Continuous gradient from top to bottom: one color per line."""
    from rich.text import Text

    text = Text(no_wrap=True, overflow="ignore")
    lines = logo.splitlines()
    for i, line in enumerate(lines):
        style = f"bold {_ramp_at(colors, i / max(len(lines) - 1, 1))}"
        for char in line:
            text.append(char, style=style)
        if i < len(lines) - 1:
            text.append("\n")
    return text


def diagonal(logo: str, colors: list[str]):
    """Diagonal gradient: (x + y) normalized over the block."""
    from rich.text import Text

    text = Text(no_wrap=True, overflow="ignore")
    lines = logo.splitlines()
    width = max((len(line) for line in lines), default=1)
    total = max((width - 1) + (len(lines) - 1), 1)
    for i, line in enumerate(lines):
        for pos, char in enumerate(line):
            text.append(char, style=f"bold {_ramp_at(colors, (pos + i) / total)}")
        if i < len(lines) - 1:
            text.append("\n")
    return text


def noise(logo: str, colors: list[str], seed: int = 0):
    """Each character takes a random shade from the ramp.

    The fixed seed keeps the logo reproducible: without it, the logo would change
    on every CLI startup.
    """
    import random

    from rich.text import Text

    rng = random.Random(seed)
    text = Text(no_wrap=True, overflow="ignore")
    lines = logo.splitlines()
    for i, line in enumerate(lines):
        for char in line:
            text.append(char, style=f"bold {_ramp_at(colors, rng.random())}")
        if i < len(lines) - 1:
            text.append("\n")
    return text


MODES = {
    "zones": zones,
    "horizontal": horizontal,
    "vertical": vertical,
    "diagonal": diagonal,
    "noise": noise,
}

#: `zones` es el default histórico y el que mejor tolera terminales angostas.
DEFAULT_MODE = "zones"


def describe() -> list[tuple[str, str]]:
    """Name and user-facing description of each mode, in listing order.

    The descriptions come from the message catalog, as `mode.<name>`, and not from the
    docstrings: those are embedded in ejected modules, always in English.
    """
    return [(name, _t(f"mode.{name}")) for name in MODES]


def render(logo: str, colors: list[str], mode: str = DEFAULT_MODE, seed: int = 0):
    """Aplica un modo por nombre. `seed` solo lo usa `noise`."""
    if mode not in MODES:
        raise ValueError(_t("mode.unknown", mode=mode, options=", ".join(MODES)))
    if mode == "noise":
        return MODES[mode](logo, colors, seed=seed)
    return MODES[mode](logo, colors)


def mode_source(mode: str) -> str:
    """Embeddable source of the mode: color helpers plus the mode renamed to `_colorize`.

    Without the `build_logo_text` wrapper, so each template can add its own.
    """
    import inspect

    if mode not in MODES:
        raise ValueError(_t("mode.unknown", mode=mode, options=", ".join(MODES)))

    helpers = [_hex_to_rgb, _rgb_to_hex, _lerp, _ramp_at]
    parts = [inspect.getsource(fn) for fn in helpers] if mode != "zones" else []
    body = inspect.getsource(MODES[mode]).replace(f"def {mode}(", "def _colorize(", 1)
    parts.append(body)
    return "\n\n".join(part.rstrip() + "\n" for part in parts)


def source_for(mode: str, seed: int = 0) -> str:
    """El código fuente del modo, listo para incrustar en el CLI destino.

    Devuelve los helpers de color más la función del modo, renombrada a
    `build_logo_text` para que el módulo generado tenga siempre la misma interfaz.
    """
    call = f"_colorize(logo, COLORS, seed={seed})" if mode == "noise" else "_colorize(logo, COLORS)"
    wrapper = (
        "def build_logo_text(logo: str):\n"
        '    """Color the art with the project palette, character by character."""\n'
        f"    return {call}\n"
    )
    return mode_source(mode) + "\n\n" + wrapper
