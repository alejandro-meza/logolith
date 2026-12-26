"""Versioned public API for rendering logos without importing the CLI."""

from __future__ import annotations

from rich.text import Text

from . import art, colorize
from .i18n import t

API_VERSION = 1


def fonts() -> list[str]:
    """Return the installed font catalogue without loading individual fonts."""
    return art.available_fonts()


def modes() -> list[str]:
    """Return coloring modes in the same order as the CLI."""
    return list(colorize.MODES)


def render(
    wordmark: str,
    *,
    font: str,
    colors: list[str],
    mode: str = "zones",
    seed: int = 0,
) -> Text:
    """Render a wordmark using the same art and coloring as the sample sheet.

    Unknown or unloadable fonts, blank renders, unknown modes and empty
    palettes raise ValueError. The API never prints the rendered logo.
    """
    if not colors:
        raise ValueError(t("runtime.empty_palette", colors=colors))
    try:
        logo = art.render(wordmark, font)
    except Exception as exc:
        # Broken pyfiglet fonts raise several unrelated exception types.
        raise ValueError(t("runtime.font_not_loaded", font=font)) from exc
    if not logo.strip():
        raise ValueError(t("runtime.blank", font=font, wordmark=wordmark))
    return colorize.render(logo, colors, mode, seed=seed)
