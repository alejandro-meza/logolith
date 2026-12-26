"""``--help`` and usage errors in the interface language.

Typer builds the command tree every time the app runs, so the tree can be translated
in place while it is being built: nothing has to be restored afterwards.
"""

from __future__ import annotations

import re
from typing import Any

from typer import rich_utils
from typer.core import TyperGroup

from . import settings
from .i18n import current_language
from .messages.help import HELP, TYPER_TEXTS, USAGE_ERRORS, USAGE_PREFIX

# Typer offers no way to translate these. One it stops defining is simply not used.
_TYPER_ORIGINALS = {name: getattr(rich_utils, name, None) for name in TYPER_TEXTS}


def _translate(text: str) -> str:
    return HELP.get(text, {}).get(current_language(), text)


def _localized_context(base: type) -> type:
    class LocalizedFormatter(base.formatter_class):  # type: ignore[name-defined, misc]
        def write_usage(self, prog: str, args: str = "", prefix: str | None = None) -> None:
            super().write_usage(prog, args, prefix or USAGE_PREFIX[current_language()])

    class LocalizedContext(base):  # type: ignore[misc]
        formatter_class = LocalizedFormatter

        def __init__(self, command: Any, *args: Any, **kwargs: Any) -> None:
            super().__init__(command, *args, **kwargs)
            # A command only creates --help once it has a context.
            option = command.get_help_option(self)
            if option is not None and option.help:
                option.help = _translate(option.help)

    return LocalizedContext


def _localize(command: Any) -> None:
    if command.help:
        command.help = _translate(command.help)
    for param in command.params:
        if getattr(param, "help", None):
            param.help = _translate(param.help)
    command.context_class = _localized_context(command.context_class)
    for child in getattr(command, "commands", {}).values():
        _localize(child)


def usage_message(message: str) -> str:
    """A usage error in the interface language; what is not recognized stays as it is."""
    for pattern, replacement in USAGE_ERRORS.get(current_language(), ()):
        message = re.sub(pattern, replacement, message, flags=re.DOTALL)
    return message


class LocalizedGroup(TyperGroup):
    """The root command: picks the language, then translates the tree under it."""

    def __init__(self, **attrs: Any) -> None:
        super().__init__(**attrs)
        settings.activate_language()
        for name, original in _TYPER_ORIGINALS.items():
            if original is not None:
                text = TYPER_TEXTS[name].get(current_language(), original)
                setattr(rich_utils, name, text)
        _localize(self)

    def make_context(self, *args: Any, **kwargs: Any) -> Any:
        return self._with_localized_errors(super().make_context, *args, **kwargs)

    def invoke(self, ctx: Any) -> Any:
        return self._with_localized_errors(super().invoke, ctx)

    @staticmethod
    def _with_localized_errors(call: Any, *args: Any, **kwargs: Any) -> Any:
        try:
            return call(*args, **kwargs)
        except Exception as err:
            # Recognized by its method: recent versions of Typer vendor their own click.
            if hasattr(err, "format_message"):
                message = usage_message(err.format_message())
                err.format_message = lambda: message  # type: ignore[method-assign]
            raise
