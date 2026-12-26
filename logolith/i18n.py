"""User-facing text in every supported language.

The texts live in ``logolith/messages/``, one module per area, as
``MESSAGES = {"area.name": {"en": "...", "es": "..."}}`` with ``str.format``
placeholders. To add a language, add it to ``LANGUAGES`` and to every entry; a
missing entry falls back to English.

Importing logolith as a library never reads the saved settings: only the CLI calls
``settings.activate_language()``.
"""

from __future__ import annotations

import os
from typing import Any

#: Code -> name in its own language, in the order the wizard offers them.
LANGUAGES = {"en": "English", "es": "Español"}
DEFAULT_LANGUAGE = "en"
OVERRIDE_VARIABLE = "LOGOLITH_LANG"
LOCALE_VARIABLES = ("LC_ALL", "LC_MESSAGES", "LANG")

_language: str | None = None
_catalog: dict[str, dict[str, str]] | None = None


def set_language(language: str | None) -> None:
    global _language
    _language = language if language in LANGUAGES else None


def language_override() -> str | None:
    """The language fixed by the environment variable, if it names a supported one."""
    value = os.environ.get(OVERRIDE_VARIABLE, "").lower()
    return value if value in LANGUAGES else None


def system_language() -> str | None:
    """The supported language of the first nonempty locale variable, if any."""
    for variable in LOCALE_VARIABLES:
        value = os.environ.get(variable)
        if value:
            code = value.replace("-", "_").split(".")[0].split("@")[0].split("_")[0].lower()
            return code if code in LANGUAGES else None
    return None


def current_language() -> str:
    return language_override() or _language or DEFAULT_LANGUAGE


def catalog() -> dict[str, dict[str, str]]:
    global _catalog
    if _catalog is None:
        from .messages import cli, core, skill, wizard

        merged: dict[str, dict[str, str]] = {}
        for module in (core, cli, skill, wizard):
            if repeated := merged.keys() & module.MESSAGES.keys():
                raise RuntimeError(f"duplicate message keys: {sorted(repeated)}")
            merged.update(module.MESSAGES)
        _catalog = merged
    return _catalog


def t(key: str, **params: Any) -> str:
    """The text of ``key`` in the current language."""
    texts = catalog()[key]
    template = texts.get(current_language()) or texts[DEFAULT_LANGUAGE]
    return template.format(**params)


def plural(key: str, n: int) -> str:
    """The ``.one`` or ``.other`` form of ``key``, with ``n`` as its placeholder."""
    return t(f"{key}.{'one' if n == 1 else 'other'}", n=n)
