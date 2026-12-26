"""The user's saved settings: today, only the interface language.

One line of TOML in ``~/.config/logolith/config.toml``. It is read and written as
text because Python 3.10 has no TOML parser and one value does not justify a
dependency; any other content of the file is kept.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from . import i18n

_LANGUAGE_LINE = re.compile(r"""^[ \t]*language[ \t]*=[ \t]*["']([^"'\n]*)["'].*$""", re.MULTILINE)


def config_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME", "")
    # The XDG specification says to ignore a relative path.
    root = Path(base) if os.path.isabs(base) else Path.home() / ".config"
    return root / "logolith" / "config.toml"


def saved_language() -> str | None:
    """The saved language, or None if there is none or it cannot be used."""
    try:
        match = _LANGUAGE_LINE.search(config_path().read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, RuntimeError):
        return None
    return match[1] if match and match[1] in i18n.LANGUAGES else None


def save_language(language: str) -> Path:
    """Save the language and return the file written. Raises OSError if it cannot."""
    if language not in i18n.LANGUAGES:
        raise ValueError(f"Unsupported language: {language!r}")
    path = config_path()
    line = f'language = "{language}"'
    try:
        current = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        current = ""
    if _LANGUAGE_LINE.search(current):
        text = _LANGUAGE_LINE.sub(line, current, count=1)
    else:
        # At the top, so it never lands inside a table.
        text = f"{line}\n{current}"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def activate_language() -> None:
    """Use the saved language or, without one, the system's."""
    i18n.set_language(saved_language() or i18n.system_language())
