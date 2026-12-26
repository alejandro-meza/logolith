"""Generación del arte ASCII. El logo SIEMPRE sale de acá, nunca se tipea a mano.

Un bloque escrito a mano se desalinea en cuanto alguien cambia una letra, y no hay
forma de regenerarlo con otra fuente. Todo lo demás del paquete (coloreado, matriz,
scaffold) parte de la salida de `render()`.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

from .i18n import catalog, t

try:
    import pyfiglet
except ImportError:  # pragma: no cover - depende del entorno
    sys.stderr.write("pyfiglet is missing. Install it with: pip install pyfiglet\n")
    # `from None`: el mensaje de arriba ya dice todo; el traceback del ImportError
    # solo agrega ruido a una terminal.
    raise SystemExit(1) from None


class FontNotFound(Exception):
    """La fuente pedida no existe en pyfiglet."""


#: Fuentes probadas en CLIs reales. pyfiglet trae ~570; estas tres cubren el
#: espectro útil: itálica, bloques compactos y clásica legible.
#: The description of each one is in the message catalog, as `font.<name>`.
RECOMMENDED_FONTS = ("slant", "smblock", "standard")

#: Las que recorre la matriz de variantes si no se acota con --font.
DEFAULT_FONTS = list(RECOMMENDED_FONTS)

#: pyfiglet envuelve a 80 columnas por defecto: en una fuente ancha el wordmark se
#: parte y las últimas letras aparecen en un segundo bloque debajo, sin aviso. Peor
#: aún, el ancho medido queda por debajo del límite y la fuente parece entrar. Acá
#: el envoltorio se desactiva: medir el ancho REAL es justamente lo que hace falta
#: para decidir si entra.
NO_WRAP = 10_000


def available_fonts() -> list[str]:
    """Todas las fuentes que pyfiglet tiene instaladas."""
    return sorted(pyfiglet.FigletFont.getFonts())


def pad_to_equal_width(art: str) -> str:
    """Rellena a la derecha hasta el ancho máximo.

    El coloreado por posición asume que todas las líneas miden lo mismo: sin esto,
    los gradientes horizontales se desfasan línea a línea.
    """
    lines = art.splitlines()
    width = max((len(line) for line in lines), default=0)
    return "\n".join(line.ljust(width) for line in lines)


def render(text: str, font: str = "slant", *, for_catalog: bool = False) -> str:
    """El arte de `text` en `font`, recortado y alineado."""
    art = None
    if for_catalog:
        from ._catalog import measure_art

        art = measure_art(text, font, NO_WRAP)
    try:
        # `justify="left"` no es decorativo: cuatro fuentes son de derecha a
        # izquierda (jerusalem, ivrit, mshebrew210, mirror) y con la justificación
        # automática pyfiglet las rellena a la izquierda hasta el ancho pedido. Con
        # NO_WRAP eso daba logos de 9999 columnas. En las 567 restantes no cambia
        # un solo byte: ya venían justificadas a la izquierda.
        if art is None:
            art = pyfiglet.figlet_format(text, font=font, width=NO_WRAP, justify="left")
    except pyfiglet.FontNotFound as exc:
        raise FontNotFound(t("font.not_found", font=font)) from exc
    return pad_to_equal_width(art.strip("\n"))


def width_of(text: str, font: str) -> int | None:
    """Ancho en columnas, o None si la fuente no existe."""
    try:
        return max((len(line) for line in render(text, font).splitlines()), default=0)
    except Exception:
        # pyfiglet levanta varios tipos distintos ante una fuente rota; acá solo
        # interesa "no se pudo medir", que el llamador reporta como '—'.
        return None


def measure(text: str, fonts: list[str]) -> list[tuple[str, int | None]]:
    """Ancho de `text` en cada fuente, en el orden pedido."""
    return [(font, width_of(text, font)) for font in fonts]


#: La que gana cuando entra. No es la más compacta ni la más vistosa: es la que
#: más se ve en CLIs reales, y en un logo de arranque la familiaridad vale más que
#: el ahorro de columnas. La clasificación decide entre el resto, no contra esta.
PREFERRED_FONT = "slant"


def recommend(
    text: str, fonts: list[str], max_width: int = 80, narrow: int = 60
) -> tuple[str | None, str]:
    """Elige la fuente que entra con más margen, y explica por qué."""
    return recommend_from(classify(text, fonts), max_width=max_width, narrow=narrow)


def recommend_from(
    profiles: list[FontProfile], max_width: int = 80, narrow: int = 60
) -> tuple[str | None, str]:
    """Igual que `recommend`, sobre un catálogo ya medido.

    Recorrer las ~570 fuentes cuesta ~2s, así que quien ya llamó a `classify()` no
    debería pagarlo de nuevo sólo para pedir la recomendación.

    Prioriza que entre en terminal angosta: un logo que se corta en 60 columnas es
    peor que uno menos vistoso que siempre se ve entero. Dentro de lo que entra,
    prefiere `PREFERRED_FONT`, pero dice cuál es la más compacta que dibuja bien,
    para que la decisión quede a la vista en vez de escondida en la regla.
    """
    if not profiles:
        return None, t("recommend.none_exist")

    # Descartar lo que no sirve como logo antes de comparar anchos: sin esto la
    # más angosta del catálogo siempre sería `term`, que devuelve el texto tal cual.
    candidates = [p for p in profiles if p.is_banner and not p.too_tall]
    if not candidates:
        return None, t("recommend.none_usable", count=len(profiles), max_height=MAX_HEIGHT)

    fits_narrow = [p for p in candidates if p.width <= narrow]
    fits_max = [p for p in candidates if p.width <= max_width]

    if fits_narrow:
        # `classify` ordena por ancho, así que la primera es la más compacta.
        smallest = fits_narrow[0]
        chosen = next((p for p in fits_narrow if p.name == PREFERRED_FONT), smallest)
        why = t("recommend.fits", width=chosen.width, narrow=narrow)
        if chosen.name == PREFERRED_FONT:
            why += t("recommend.preferred")
        if smallest.name != chosen.name:
            why += t("recommend.smallest", font=smallest.name, width=smallest.width)
        if len(fits_narrow) > 1:
            why += t("recommend.others", count=len(fits_narrow))
        return chosen.name, why

    if fits_max:
        chosen = fits_max[0]
        return chosen.name, t("recommend.only_wide", width=chosen.width, max_width=max_width)

    return None, t("recommend.none_fits", max_width=max_width)


# --- clasificación del catálogo ------------------------------------------------
#
# pyfiglet trae ~570 fuentes y `RECOMMENDED_FONTS` expone tres. En el medio no
# había nada: `--all` volcaba la lista alfabética completa, donde una fuente que
# entra en 36 columnas y otra que necesita 140 se ven igual. Lo que sigue mide el
# catálogo para un wordmark concreto y lo ordena por lo único que decide si sirve:
# cuánto ocupa.
#
# La medición es por wordmark y no una tabla precalculada, a propósito. El ancho
# de una fuente depende de las letras que le tocan, así que una tabla fija sería
# válida para "logolith" y mentira para cualquier otro texto. Además se
# desincronizaría de la versión de pyfiglet instalada: el mismo modo de falla que
# tenía la versión escrita a mano en pyproject.

#: Upper limit of each tier, in columns. Above the last one: `oversized`.
TIER_LIMITS = {"compact": 40, "medium": 60, "wide": 80}
OVERSIZED = "oversized"

#: Names and descriptions are in the message catalog, as `tier.<name>`.
TIERS = (*TIER_LIMITS, OVERSIZED)


def parse_tier(name: str) -> str | None:
    """The tier called `name` in any interface language, or None.

    Every language is accepted, whatever the current one, so a script keeps working
    when the language changes.
    """
    wanted = name.strip().lower()
    for tier in TIERS:
        if wanted == tier or wanted in catalog()[f"tier.{tier}"].values():
            return tier
    return None


#: Alto máximo tolerable para un banner de arranque. Más que esto empuja el
#: prompt fuera de la pantalla en cada invocación del CLI.
MAX_HEIGHT = 12


@dataclass(frozen=True)
class FontProfile:
    """Lo que hay que saber de una fuente para decidir si sirve para un wordmark."""

    name: str
    width: int
    height: int
    #: False si el arte usa caracteres fuera de ASCII. No es un defecto, pero el
    #: arte viaja como .txt a otro proyecto: si la terminal de destino no tiene
    #: esos glifos, el logo se ve roto y no hay forma de saberlo desde acá.
    ascii_only: bool
    #: True si el arte contiene el wordmark tal cual, escrito con letras normales.
    #: Un puñado de "fuentes" no dibujan nada: `term` y `mnemonic` devuelven el
    #: texto sin tocar, `icl-1900` y `dwhistled` lo copian arriba y anotan debajo.
    literal: bool
    tier: str

    @property
    def too_tall(self) -> bool:
        return self.height > MAX_HEIGHT

    @property
    def is_banner(self) -> bool:
        """False para lo que no dibuja un logo, aunque pyfiglet lo liste como fuente.

        Dos formas de no serlo: devolver el texto literal, y ocupar una sola línea
        —ahí caen las codificaciones (`hex`, `morse`, `binary`) y las de una sola
        fila de glifos—. Ninguna sirve como banner de arranque, y como son las más
        chicas del catálogo encabezan el tramo `compact` si no se las marca.
        """
        return self.height > 1 and not self.literal

    @property
    def usable(self) -> bool:
        """Entra en pantalla Y dibuja algo."""
        return self.tier != OVERSIZED and not self.too_tall and self.is_banner


def tier_of(width: int) -> str:
    """El tramo al que pertenece un ancho."""
    for tier, limit in TIER_LIMITS.items():
        if width <= limit:
            return tier
    return OVERSIZED


def profile(text: str, font: str) -> FontProfile | None:
    """Mide `text` en `font`, o None si la fuente no renderiza nada legible.

    Nueve de las fuentes empaquetadas están rotas o devuelven vacío. Devolver None
    en vez de propagar la excepción deja que el llamador recorra el catálogo entero
    sin envolver cada fuente en su propio try.
    """
    try:
        art = render(text, font, for_catalog=True)
    except Exception:
        return None
    lines = art.splitlines()
    if not any(line.strip() for line in lines):
        return None
    width = max(len(line) for line in lines)
    return FontProfile(
        name=font,
        width=width,
        height=len(lines),
        ascii_only=art.isascii(),
        literal=len(text) > 1 and text in art,
        tier=tier_of(width),
    )


def classify(text: str, fonts: list[str] | None = None) -> list[FontProfile]:
    """Perfil de cada fuente para `text`, de la más compacta a la más ancha.

    Omite las que no renderizan. PyFiglet compone el texto con los glifos pedidos.
    """
    names = available_fonts() if fonts is None else fonts
    profiles = (profile(text, name) for name in names)
    return sorted(
        (p for p in profiles if p is not None),
        key=lambda p: (p.width, p.height, p.name),
    )


# --- catalogue browsing ---------------------------------------------------------
#
# The wizard and `fonts --preview` walk the same list in the same order, so "font
# 23" means the same thing in both. Both functions are pure: they take profiles
# that were already measured, so changing a filter or a page never re-measures.


def browse(
    profiles: list[FontProfile], *, tier: str | None = None, ascii_only: bool = False
) -> list[FontProfile]:
    """Usable fonts for a wordmark: recommended first, then narrowest to widest.

    `profiles` must come from `classify()`, whose order (width, height, name) is
    kept for everything that is not recommended.
    """
    selected = [
        p
        for p in profiles
        if p.usable and (tier is None or p.tier == tier) and (not ascii_only or p.ascii_only)
    ]
    by_name = {p.name: p for p in selected}
    pinned = [by_name[name] for name in RECOMMENDED_FONTS if name in by_name]
    return pinned + [p for p in selected if p.name not in RECOMMENDED_FONTS]


@dataclass(frozen=True)
class Page:
    """One page of a browse list. `start` is the 1-based position of `items[0]`."""

    items: list
    number: int
    pages: int
    total: int
    start: int


def page(items: list, number: int, size: int) -> Page:
    """Page `number` (1-based) of `items`; `size <= 0` puts everything on one page."""
    total = len(items)
    size = (total or 1) if size <= 0 else size
    pages = max(1, -(-total // size))
    if not 1 <= number <= pages:
        raise ValueError(t("art.page_out_of_range", number=number, pages=pages))
    offset = (number - 1) * size
    return Page(items[offset : offset + size], number, pages, total, offset + 1)
