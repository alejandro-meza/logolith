"""The wizard's "← Back": every step after the text can go back one step."""

from __future__ import annotations

import re
import shlex
from types import SimpleNamespace

import pytest
import questionary
from prompt_toolkit.key_binding import KeyBindings
from typer.testing import CliRunner

from logolith import art, wizard
from logolith.cli import app


class ScriptedQuestionary:
    """Answers select/text/confirm from scripts and records every select menu."""

    Choice = questionary.Choice
    Separator = questionary.Separator
    Style = questionary.Style

    def __init__(self, picks, texts=(), confirms=()):
        self.picks = list(picks)
        self.texts = list(texts)
        self.confirms = list(confirms)
        self.menus = []

    def select(self, message, choices, **kwargs):
        self.menus.append((message, choices, kwargs.get("default")))
        assert self.picks, f"no scripted answer for {message!r}"
        return _Answer(self.picks.pop(0)(choices))

    def text(self, *_, **__):
        return _Answer(self.texts.pop(0))

    def confirm(self, *_, **__):
        return _Answer(self.confirms.pop(0))


class _Answer:
    def __init__(self, value):
        self.value = value
        self.application = SimpleNamespace(key_bindings=KeyBindings())

    def ask(self):
        return self.value


def labelled(text):
    def pick(choices):
        found = [c for c in choices if isinstance(c, questionary.Choice) and text in c.title]
        assert found, f"no choice labelled {text!r} in {[getattr(c, 'title', c) for c in choices]}"
        return found[0].value

    return pick


BACK = labelled("← Back")


@pytest.fixture(autouse=True)
def fast_catalogue(monkeypatch):
    profiles = art.classify("knocker", ["slant", "smblock", "standard", "banner", "big"])
    monkeypatch.setattr(art, "classify", lambda text, fonts=None: profiles)
    monkeypatch.setattr("logolith.logo.render_logo", lambda: None)


def run(monkeypatch, fake):
    monkeypatch.setattr(questionary, "select", fake.select)
    monkeypatch.setattr(questionary, "text", fake.text)
    monkeypatch.setattr(questionary, "confirm", fake.confirm)
    wizard.run()
    return [message for message, _, _ in fake.menus]


def test_every_menu_after_the_text_offers_back(monkeypatch):
    fake = ScriptedQuestionary(
        [
            labelled("slant"),
            labelled("1 ·"),
            labelled("Cyan"),
            labelled("vertical"),
            labelled("Light → dark"),
            labelled("Cancel"),
        ],
        texts=["knocker"],
    )
    run(monkeypatch, fake)
    for message, choices, _ in fake.menus:
        assert any(isinstance(c, questionary.Choice) and c.value is wizard.BACK for c in choices), (
            message
        )


def test_back_from_colors_returns_to_the_font_with_it_preselected(monkeypatch):
    fake = ScriptedQuestionary(
        [labelled("smblock"), BACK, labelled("standard"), labelled("Cancel")],
        texts=["knocker"],
    )
    # After picking standard the next step is colors: cancel there with Ctrl-C.
    fake.picks[3] = lambda choices: None
    messages = run(monkeypatch, fake)
    assert messages == [
        "Choose the font",
        "How many colors do you want to define?",
        "Choose the font",
        "How many colors do you want to define?",
    ]
    assert fake.menus[2][2] == "smblock"


def test_back_from_the_first_color_returns_to_how_many(monkeypatch):
    fake = ScriptedQuestionary(
        [labelled("slant"), labelled("2 ·"), labelled("Red"), BACK, BACK, lambda c: None],
        texts=["knocker"],
    )
    messages = run(monkeypatch, fake)
    assert messages == [
        "Choose the font",
        "How many colors do you want to define?",
        "First color (#rrggbb)",
        "Second color (#rrggbb)",
        "First color (#rrggbb)",
        "How many colors do you want to define?",
    ]
    assert fake.menus[4][2] == "#dc2626", "the first color keeps what was picked"
    assert fake.menus[5][2] == 2


def test_back_from_the_font_returns_to_the_text_keeping_it(monkeypatch):
    fake = ScriptedQuestionary([BACK, lambda c: None], texts=["knocker", "knocker"])
    texts_seen = []
    original = fake.text

    def text(message, default="", **kwargs):
        texts_seen.append(default)
        return original(message, default=default, **kwargs)

    fake.text = text
    run(monkeypatch, fake)
    assert texts_seen == ["", "knocker"]


def test_seed_step_is_skipped_both_ways_unless_noise(monkeypatch):
    fake = ScriptedQuestionary(
        [
            labelled("slant"),
            labelled("1 ·"),
            labelled("Cyan"),
            labelled("vertical"),
            labelled("Light → dark"),
            BACK,  # from the last step: orientation, not seed
            BACK,  # from orientation: mode
            labelled("noise"),
            labelled("Light → dark"),
            labelled("Use seed 0"),
            BACK,  # from the last step: seed, because the mode is noise now
            lambda c: None,
        ],
        texts=["knocker"],
    )
    messages = run(monkeypatch, fake)
    assert messages[4:] == [
        "Gradient direction",
        "Next step",
        "Gradient direction",
        "Gradient mode",
        "Gradient direction",
        "Seed for the noise mode",
        "Next step",
        "Seed for the noise mode",
    ]


def test_declining_the_export_returns_to_the_last_step(monkeypatch, tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / "demo_cli").mkdir()
    (tmp_path / "demo_cli" / "__init__.py").touch()
    monkeypatch.chdir(tmp_path)
    fake = ScriptedQuestionary(
        [
            labelled("slant"),
            labelled("1 ·"),
            labelled("Cyan"),
            labelled("vertical"),
            labelled("Light → dark"),
            labelled("Export"),
            labelled("demo_cli"),
            labelled("Cancel"),
        ],
        texts=["knocker"],
        confirms=[False],
    )
    messages = run(monkeypatch, fake)
    assert messages[-3:] == ["Next step", "Which package to export to?", "Next step"]
    assert not (tmp_path / "demo_cli" / "logo").exists()


def test_the_wizard_records_the_command_it_is_equivalent_to(monkeypatch, tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / "demo_cli").mkdir()
    (tmp_path / "demo_cli" / "__init__.py").touch()
    monkeypatch.chdir(tmp_path)
    fake = ScriptedQuestionary(
        [
            labelled("slant"),
            labelled("1 ·"),
            labelled("Cyan"),
            labelled("vertical"),
            labelled("Light → dark"),
            labelled("Export"),
            labelled("demo_cli"),
        ],
        texts=["knocker"],
        confirms=[True],
    )
    run(monkeypatch, fake)
    logo = tmp_path / "demo_cli" / "logo"
    written = {path.name: path.read_bytes() for path in logo.iterdir()}
    assert set(written) == {"__init__.py", "logo.txt", "README.md"}

    comment = re.findall(r"^#   (.*)$", written["__init__.py"].decode(), re.M)
    args = shlex.split("\n".join(comment).replace("\\\n", " "))
    for path in logo.iterdir():
        path.unlink()
    assert CliRunner().invoke(app, args[1:]).exit_code == 0
    assert {path.name: path.read_bytes() for path in logo.iterdir()} == written


def test_an_invalid_custom_color_is_asked_again(monkeypatch):
    fake = ScriptedQuestionary(
        [labelled("slant"), labelled("1 ·"), labelled("Type another"), labelled("1 ·")],
        texts=["knocker", "not-a-color"],
    )
    fake.picks.append(lambda c: None)
    messages = run(monkeypatch, fake)
    assert messages[-2:] == ["How many colors do you want to define?", "Base color (#rrggbb)"]
