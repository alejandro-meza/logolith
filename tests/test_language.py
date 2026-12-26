"""The interface language: catalogs, which one wins, where it is saved."""

from __future__ import annotations

import os
import re
import string
from unittest import mock

import pytest
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput
from typer.main import get_command
from typer.testing import CliRunner

from logolith import art, i18n, settings, wizard
from logolith.cli import app
from logolith.messages.help import HELP, USAGE_ERRORS, USAGE_PREFIX

runner = CliRunner()


def run(*args, **env):
    # Not runner.invoke(env=...): the command tree is built, in its language, before that applies.
    with mock.patch.dict(os.environ, env):
        return runner.invoke(app, list(args))


def flat(text):
    """One line, without panel borders or the colors Typer forces on GitHub Actions."""
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", text).replace("│", " ").split())


# --- catalogs -------------------------------------------------------------------


def test_every_message_has_every_language_with_the_same_placeholders():
    for key, texts in i18n.catalog().items():
        assert set(texts) == set(i18n.LANGUAGES), key
        fields = {
            frozenset(name for _, name, _, _ in string.Formatter().parse(text) if name is not None)
            for text in texts.values()
        }
        assert len(fields) == 1, key


def test_every_help_text_is_translated_and_no_translation_is_left_over():
    # Built in English, so what the tree holds is the text the commands declare.
    used = {"Show this message and exit."}

    def collect(command):
        used.add(command.help)
        used.update(param.help for param in command.params if getattr(param, "help", None))
        for child in getattr(command, "commands", {}).values():
            collect(child)

    collect(get_command(app))
    assert used == set(HELP)
    others = set(i18n.LANGUAGES) - {"en"}
    assert all(set(translations) == others for translations in HELP.values())
    assert set(USAGE_ERRORS) == others
    assert set(USAGE_PREFIX) == set(i18n.LANGUAGES)


# --- which language wins ----------------------------------------------------------


@pytest.mark.parametrize(
    ("variables", "expected"),
    [
        ({}, None),
        ({"LANG": "es_AR.UTF-8"}, "es"),
        ({"LANG": "es-419"}, "es"),
        ({"LANG": "ES_es@euro"}, "es"),
        ({"LANG": "C.UTF-8"}, None),
        ({"LANG": "pt_BR.UTF-8"}, None),
        ({"LANG": "es_AR.UTF-8", "LC_MESSAGES": "en_US.UTF-8"}, "en"),
        ({"LANG": "en_US.UTF-8", "LC_ALL": "es_AR.UTF-8"}, "es"),
        ({"LANG": "es_AR.UTF-8", "LC_ALL": ""}, "es"),
    ],
)
def test_system_language_follows_the_locale_variables(monkeypatch, variables, expected):
    for name, value in variables.items():
        monkeypatch.setenv(name, value)
    assert i18n.system_language() == expected


def test_precedence_is_variable_then_saved_then_system_then_english():
    assert "Language: English (en)" in run("language").output
    assert "Idioma: Español (es)" in run("language", LANG="es_AR.UTF-8").output
    settings.save_language("en")
    assert "Language: English (en)" in run("language", LANG="es_AR.UTF-8").output
    assert "Idioma: Español (es)" in run("language", LOGOLITH_LANG="es").output
    # An unsupported value is as if the variable were not set.
    assert "Language: English (en)" in run("language", LOGOLITH_LANG="fr").output


def test_the_library_does_not_read_the_users_settings(monkeypatch):
    settings.save_language("es")
    monkeypatch.setenv("LANG", "es_AR.UTF-8")
    with pytest.raises(art.FontNotFound, match="not found"):
        art.render("x", "no-such-font")


# --- logolith language --------------------------------------------------------------


def test_language_command_saves_and_answers_in_the_new_language():
    result = run("language", "es")
    assert result.exit_code == 0
    assert "Idioma: Español, guardado en" in result.output
    assert settings.saved_language() == "es"
    assert "Muestra la versión y sale." in flat(run("--help").output)


def test_language_command_warns_when_the_variable_wins():
    result = run("language", "es", LOGOLITH_LANG="en")
    assert result.exit_code == 0
    assert "takes precedence" in flat(result.output)
    assert settings.saved_language() == "es"


def test_language_command_rejects_an_unknown_language():
    result = run("language", "fr", LOGOLITH_LANG="es")
    assert result.exit_code == 2
    assert "no es una de las opciones" in flat(result.output)
    assert settings.saved_language() is None


def test_language_command_reports_a_folder_it_cannot_write(tmp_path):
    (tmp_path / "file").write_text("")
    result = run("language", "es", XDG_CONFIG_HOME=str(tmp_path / "file"))
    assert result.exit_code == 1
    assert "Could not save the language" in result.output


# --- the settings file --------------------------------------------------------------


@pytest.mark.parametrize("content", ["", "language = 'xx'\n", "not toml", "[t]\nother = 1\n"])
def test_a_file_without_a_usable_language_is_ignored(content):
    path = settings.config_path()
    path.parent.mkdir(parents=True)
    path.write_text(content, encoding="utf-8")
    assert settings.saved_language() is None


def test_saving_keeps_the_rest_of_the_file():
    path = settings.config_path()
    path.parent.mkdir(parents=True)
    path.write_text("# mine\n[table]\nkey = 1\n", encoding="utf-8")
    settings.save_language("es")
    assert path.read_text(encoding="utf-8") == 'language = "es"\n# mine\n[table]\nkey = 1\n'
    settings.save_language("en")
    assert path.read_text(encoding="utf-8") == 'language = "en"\n# mine\n[table]\nkey = 1\n'


# --- help, errors and tiers ----------------------------------------------------------


def test_help_and_usage_errors_change_with_the_language_and_back():
    for _ in range(2):
        spanish, english = run("fonts", "--help", LOGOLITH_LANG="es"), run("fonts", "--help")
        for text in ("Uso: ", "Opciones", "Argumentos", "Muestra este mensaje y sale."):
            assert text in flat(spanish.output)
        for text in ("Usage: ", "Options", "Arguments", "Show this message and exit."):
            assert text in flat(english.output)
    result = run("preview", "x", LOGOLITH_LANG="es")
    assert result.exit_code == 2
    assert "Falta la opción '--colors'." in flat(result.output)
    assert "para ver la ayuda" in flat(result.output)
    assert "Missing option '--colors'." in flat(run("preview", "x").output)


@pytest.mark.parametrize("name", ["medium", "media", "MEDIA"])
@pytest.mark.parametrize("language", ["en", "es"])
def test_tiers_are_accepted_in_any_language(name, language):
    result = run("fonts", "cli", "-f", "slant", "--tier", name, LOGOLITH_LANG=language)
    assert result.exit_code == 1, "slant is compact for this text"
    assert art.parse_tier(name) == "medium"
    assert art.parse_tier("huge") is None


# --- the wizard ----------------------------------------------------------------------


def ask_wordmark(keys, default=""):
    import questionary

    with create_pipe_input() as pipe, create_app_session(input=pipe, output=DummyOutput()):
        pipe.send_text(keys)
        return wizard._ask_wordmark(questionary, default)


CTRL_O, ENTER, DOWN = "\x0f", "\r", "\x1b[B"


def test_options_menu_changes_the_language_and_keeps_the_typed_text():
    answer = ask_wordmark(f"my-cli{CTRL_O}{ENTER}{DOWN}{ENTER}{ENTER}")
    assert answer == "my-cli"
    assert i18n.current_language() == "es"
    assert settings.saved_language() == "es"


def test_options_menu_does_not_offer_a_language_fixed_by_the_variable(monkeypatch):
    monkeypatch.setenv(i18n.OVERRIDE_VARIABLE, "en")
    calls = []
    monkeypatch.setattr(wizard, "_manage_skill", calls.append)
    assert ask_wordmark(f"x{CTRL_O}{ENTER}{ENTER}") == "x"
    assert len(calls) == 1, "the skill must be the first option"
