"""The colored art as data, and its JSON export."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from native_export import (
    COLORS,
    HARD_FONTS,
    HARD_LINES,
    URL,
    assert_same_export,
    eject,
    expected_lines,
)
from rich.cells import cell_len
from rich.color import Color, ColorSystem
from typer.testing import CliRunner

from logolith import art, colorize, json_export, spans
from logolith.cli import app

runner = CliRunner()


@pytest.mark.parametrize("mode", colorize.MODES)
@pytest.mark.parametrize("colors", [COLORS[:1], COLORS[:2], COLORS])
@pytest.mark.parametrize("font", HARD_FONTS)
def test_spans_match_the_sheet(mode, colors, font):
    logo = art.render("demo", font)
    lines = spans.split(logo, colors, mode, seed=3)
    assert ["".join(span.text for span in line) for line in lines] == logo.split("\n")

    text = colorize.render(logo, colors, mode, seed=3)
    sheet = {span.start: Color.parse(str(span.style).removeprefix("bold ")) for span in text.spans}
    offset = 0
    for line in lines:
        for span in line:
            for _ in span.text:
                assert span.rgb == tuple(sheet[offset].get_truecolor())
                assert span.ansi256 == sheet[offset].downgrade(ColorSystem.EIGHT_BIT).number
                offset += 1
        offset += 1


def test_neighbors_with_the_same_color_are_joined():
    lines = spans.split(art.render("demo", "smblock"), COLORS, "vertical")
    assert [len(line) for line in lines] == [1] * len(lines)


@pytest.mark.parametrize(
    ("logo", "colors"),
    [
        ("x", []),
        (" \n", COLORS),
        ("x", ["#abc"]),
        ("x", ["default"]),
        ("x", ["#2563eb", "red", "#0f766e"]),
    ],
)
def test_spans_reject_what_cannot_be_exported(logo, colors):
    with pytest.raises(ValueError):
        spans.split(logo, colors, "zones")


@pytest.mark.parametrize("mode", colorize.MODES)
def test_json_carries_the_art_and_its_colors(tmp_path, mode):
    result = eject("json", tmp_path / "logo.json", mode=mode, font="slant")
    assert result.exit_code == 0, result.output
    document = json.loads((tmp_path / "logo.json").read_text(encoding="utf-8"))
    lines = document.pop("lines")
    assert document.pop("logolith")
    assert document.pop("install").startswith("pipx install logolith")
    assert document.pop("command").startswith("logolith eject demo")
    assert document == {"version": 1, "generator": URL, "mode": mode, "colors": COLORS, "width": 28}
    assert lines == [
        [{"text": s.text, "rgb": list(s.rgb), "ansi256": s.ansi256} for s in line]
        for line in expected_lines("slant", mode)
    ]
    rebuilt = "\n".join("".join(span["text"] for span in line) for line in lines)
    assert rebuilt == art.render("demo", "slant")


def test_json_keeps_the_hard_characters():
    document = json.loads(json_export.build_module(HARD_LINES, mode="zones", colors=COLORS))
    assert [[s["text"] for s in line] for line in document["lines"]] == [
        [s.text for s in line] for line in HARD_LINES
    ]


def test_json_goes_alone_to_standard_output():
    result = runner.invoke(app, ["eject", "demo", "--format", "json", "--colors", "#2563eb"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["mode"] == colorize.DEFAULT_MODE


def test_json_guide_describes_every_field(tmp_path):
    result = eject("json", tmp_path / "logo.json")
    assert result.exit_code == 0, result.output
    guide = (tmp_path / "README.md").read_text(encoding="utf-8")
    document = json.loads((tmp_path / "logo.json").read_text(encoding="utf-8"))
    assert URL in guide
    for name in [*document, *document["lines"][0][0]]:
        assert f"`{name}`" in guide
    for variable in ("NO_COLOR", "TERM", "COLORTERM", "WT_SESSION", "TERM_PROGRAM"):
        assert f"`{variable}`" in guide


def test_invalid_color_is_a_message_and_not_a_traceback():
    result = runner.invoke(app, ["eject", "demo", "--format", "json", "--colors", "#abc"])
    assert result.exit_code == 1
    assert "Invalid color" in result.stderr


def test_json_matches_the_versioned_example(tmp_path):
    assert eject("json", tmp_path / "logo.json").exit_code == 0
    example = Path(__file__).parent / "fixtures" / "eject" / "json_diagonal"
    assert_same_export(tmp_path / "logo.json", example / "logo.json")
    assert (tmp_path / "README.md").read_bytes() == (example / "README.md").read_bytes()


def test_the_same_color_written_differently_is_one_span():
    assert len(spans.split("abcdefghijklmnop", ["#AABBCC", "#aabbcc"], "zones")[0]) == 1


def test_standard_output_is_utf8_in_any_locale():
    command = [sys.executable, "-m", "logolith", "eject", "demo", "--format", "json"]
    command += ["--font", "ansi_shadow", "--colors", "#2563eb"]
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    result = subprocess.run(command, env=env, capture_output=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert b"\r" not in result.stdout
    assert "█" in json.loads(result.stdout.decode("utf-8"))["lines"][0][0]["text"]


@pytest.mark.parametrize("font", ["smblock", "ansi_shadow", "wideterm"])
def test_width_counts_terminal_columns(font):
    logo = art.render("demo", font)
    lines = spans.split(logo, COLORS, "diagonal")
    assert spans.width(lines) == max(cell_len(line) for line in logo.split("\n"))


def test_wide_characters_count_twice():
    logo = art.render("demo", "wideterm")
    assert spans.width(spans.split(logo, COLORS, "diagonal")) == 2 * max(map(len, logo.split("\n")))


def test_width_does_not_depend_on_where_the_colors_change():
    family = "a\U0001f469\u200d\U0001f4bbb"
    whole = [[spans.Span(family, (0, 0, 0), 16)]]
    split = [[spans.Span(char, (0, 0, 0), 16) for char in family]]
    assert spans.width(whole) == spans.width(split) == cell_len(family)
