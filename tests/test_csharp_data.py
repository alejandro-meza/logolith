"""The data exposed by the C# class of `eject --format csharp`."""

from pathlib import Path

import pytest
from csharp_tools import CSharpProject, parse_data
from native_export import (
    COLORS,
    FONT,
    HARD_FONTS,
    HARD_LINES,
    assert_same_export,
    eject,
    expected_lines,
    expected_output,
    require_tool,
)
from typer.testing import CliRunner

from logolith import art, colorize, csharp_scaffold, sheet, spans
from logolith.cli import app

FIXTURE = Path(__file__).parent / "fixtures" / "eject" / "csharp_diagonal"

LONG_LINE = ("\u2588a\u2588f\u25880\u25889\u2588deadbeef" * 200) + "   "
SYNTHETIC_LINES = [
    [spans.Span("\x00\x07\x1b\t\x1f\x7f\x85\x9b\u2029\ufeff", (0, 0, 0), 0)],
    [
        spans.Span("\\u0041\\U0001f600\\x41\u4e2d\u6587\u0301\u200d", (255, 128, 0), 214),
        spans.Span("\U0010ffff\U0001f600", (1, 2, 3), 4),
    ],
    [spans.Span(LONG_LINE, (12, 34, 56), 78)],
    [],
    [spans.Span("     ", (10, 20, 30), 5)],
]

CASE_NAMES = sorted(
    [
        "default",
        "default_cli",
        "custom_colors",
        "fixture",
        "hard_lines",
        "manifest",
        "no_lines",
        "one_empty_line",
        "standalone",
        "synthetic",
        "mode_noise_seed42",
        *[f"mode_{mode}" for mode in colorize.MODES],
        *[f"font_{font}" for font in [*HARD_FONTS, "wideterm"]],
    ]
)


def _tuples(lines):
    return [[(span.text, span.rgb, span.ansi256) for span in line] for line in lines]


def test_fixture_matches_eject_byte_for_byte(tmp_path):
    output = tmp_path / "Logo.cs"
    assert eject("csharp", output).exit_code == 0
    assert_same_export(output, FIXTURE / "Logo.cs")
    assert (tmp_path / "README.md").read_bytes() == (FIXTURE / "README.md").read_bytes()


def test_string_literals_escape_non_printables_and_specials():
    text = '\x00\x07\x1b\t\u2028\u2029\ufeff\U0010ffff " \\u0041 trailing  '
    source = csharp_scaffold.build_module(
        [[spans.Span(text, (1, 2, 3), 4)], []], mode="diagonal", colors=COLORS
    )
    assert (
        '"\\u0000\\u0007\\u001b\\u0009\\u2028\\u2029\\ufeff\\U0010ffff \\" \\\\u0041 trailing  "'
        in source
    )
    assert "new Span[0]," in source
    for char in "\x00\x07\x1b\t\u2028\u2029":
        assert char not in source


def test_default_mode_matches_python_default():
    runner = CliRunner()
    args = ["eject", "demo", "--format", "csharp", "--colors", ",".join(COLORS)]
    implicit = runner.invoke(app, args)
    explicit = runner.invoke(app, [*args, "--mode", colorize.DEFAULT_MODE])
    assert implicit.exit_code == 0 and explicit.exit_code == 0
    assert implicit.stdout == explicit.stdout


def test_manifest_export_is_repeatable(tmp_path):
    manifest = tmp_path / "manifest.json"
    args = [
        "sheet",
        "demo",
        "--color",
        "#2563eb",
        "--font",
        "braced",
        "--no-color",
        "--mode",
        "horizontal",
        "--mode",
        "noise",
        "--seed",
        "11",
        "--manifest",
        str(manifest),
    ]
    assert CliRunner().invoke(app, args).exit_code == 0
    _, variants = sheet.read_manifest(manifest)
    variant = next(item for item in variants if item.mode == "noise")

    export_args = [
        "eject",
        "--format",
        "csharp",
        "--manifest",
        str(manifest),
        "--pick",
        str(variant.n),
    ]
    runner = CliRunner()
    first = runner.invoke(app, export_args)
    second = runner.invoke(app, export_args)
    assert first.exit_code == 0 and first.stdout == second.stdout
    assert variant.font == "braced" and variant.seed == 11
    assert list(variant.gradient_left_to_right) != COLORS


@pytest.mark.parametrize(
    "option", [["--runtime"], ["--package", "demo_cli"], ["--resource-rel", "logo/logo.txt"]]
)
def test_rejects_python_only_options_without_writing(tmp_path, option):
    result = eject("csharp", tmp_path / "Logo.cs", *option)
    assert result.exit_code == 1
    assert option[0] in result.stderr and "csharp" in result.stderr
    assert list(tmp_path.iterdir()) == []


@pytest.fixture(scope="module")
def csharp_data(tmp_path_factory):
    """One C# build holding every module; data dumps come from the real program."""
    require_tool("dotnet")
    root = tmp_path_factory.mktemp("csharp-data")
    project = CSharpProject(root / "project")
    expected = {}

    project.add_eject("default")
    expected["default"] = expected_lines()

    runner = CliRunner()
    default_mode_path = root / "default_mode.cs"
    args = [
        "eject",
        "demo",
        "--format",
        "csharp",
        "--font",
        FONT,
        "--colors",
        ",".join(COLORS),
    ]
    result = runner.invoke(app, [*args, "-o", str(default_mode_path)])
    assert result.exit_code == 0, result.output
    project.add_module("default_cli", default_mode_path.read_text(encoding="utf-8"))
    expected["default_cli"] = expected_lines(mode=colorize.DEFAULT_MODE)

    for mode in colorize.MODES:
        seed = 11 if mode == "noise" else 0
        name = f"mode_{mode}"
        project.add_eject(name, mode=mode, seed=seed)
        expected[name] = expected_lines(mode=mode, seed=seed)
    project.add_eject("mode_noise_seed42", mode="noise", seed=42)
    expected["mode_noise_seed42"] = expected_lines(mode="noise", seed=42)

    custom_colors = ["#123456", "#abcdef", "#fedcba"]
    project.add_eject("custom_colors", mode="horizontal", colors=custom_colors)
    expected["custom_colors"] = spans.split(art.render("demo", FONT), custom_colors, "horizontal")

    for font in [*HARD_FONTS, "wideterm"]:
        name = f"font_{font}"
        project.add_eject(name, font=font)
        expected[name] = expected_lines(font=font)

    project.add_spans("hard_lines", HARD_LINES)
    expected["hard_lines"] = HARD_LINES
    project.add_spans("synthetic", SYNTHETIC_LINES)
    expected["synthetic"] = SYNTHETIC_LINES
    project.add_spans("no_lines", [])
    expected["no_lines"] = []
    project.add_spans("one_empty_line", [[]])
    expected["one_empty_line"] = [[]]

    project.add_module("fixture", (FIXTURE / "Logo.cs").read_text(encoding="utf-8"))
    expected["fixture"] = expected_lines()

    standalone_dir = root / "standalone"
    result = eject("csharp", standalone_dir / "Logo.cs")
    assert result.exit_code == 0, result.output
    (standalone_dir / "logo.txt").unlink()
    (standalone_dir / "README.md").unlink()
    assert [path.name for path in standalone_dir.iterdir()] == ["Logo.cs"]
    project.add_module("standalone", (standalone_dir / "Logo.cs").read_text(encoding="utf-8"))
    expected["standalone"] = expected_lines()

    manifest_path = root / "manifest.json"
    sheet_args = [
        "sheet",
        "demo",
        "--color",
        "#2563eb",
        "--font",
        "braced",
        "--no-color",
        "--mode",
        "horizontal",
        "--mode",
        "noise",
        "--seed",
        "11",
        "--manifest",
        str(manifest_path),
    ]
    result = runner.invoke(app, sheet_args)
    assert result.exit_code == 0, result.output
    wordmark, variants = sheet.read_manifest(manifest_path)
    variant = next(item for item in variants if item.mode == "noise")
    manifest_logo = root / "manifest" / "Logo.cs"
    result = runner.invoke(
        app,
        [
            "eject",
            "--format",
            "csharp",
            "--manifest",
            str(manifest_path),
            "--pick",
            str(variant.n),
            "-o",
            str(manifest_logo),
        ],
    )
    assert result.exit_code == 0, result.output
    project.add_module("manifest", manifest_logo.read_text(encoding="utf-8"))
    stops = list(variant.gradient_left_to_right)
    seed = variant.seed or 0
    manifest_expected = spans.split(art.render(wordmark, variant.font), stops, variant.mode, seed)
    # The expected spans must change with the seed and the palette to catch ignoring them.
    assert manifest_expected != spans.split(
        art.render(wordmark, variant.font), stops, variant.mode, 0
    )
    assert manifest_expected != spans.split(
        art.render(wordmark, variant.font), COLORS, variant.mode, seed
    )
    expected["manifest"] = manifest_expected

    assert set(expected) == set(CASE_NAMES)
    built = project.build()
    dumps = {}
    for name in CASE_NAMES:
        code, out, err = built.run(f"data:{name}", terminal=False)
        assert (code, err) == (0, b""), f"{name}: code={code}, stderr={err!r}"
        dumps[name] = parse_data(out)
    return {"app": built, "expected": expected, "dumps": dumps}


@pytest.mark.toolchain
@pytest.mark.parametrize("name", CASE_NAMES)
def test_dumped_data_matches_expected(csharp_data, name):
    got = csharp_data["dumps"][name]["lines"]
    assert got == _tuples(csharp_data["expected"][name])


@pytest.mark.toolchain
def test_joined_spans_match_logolith_gen_with_trailing_spaces(csharp_data):
    runner = CliRunner()
    for font in [*HARD_FONTS, "wideterm"]:
        result = runner.invoke(app, ["gen", "demo", "--font", font])
        assert result.exit_code == 0
        lines = csharp_data["dumps"][f"font_{font}"]["lines"]
        joined = ["".join(span[0] for span in line) for line in lines]
        assert result.stdout == "\n".join(joined) + "\n"
        assert result.stdout == art.render("demo", font) + "\n"


@pytest.mark.toolchain
@pytest.mark.parametrize("name", CASE_NAMES)
def test_width_matches_spans_width(csharp_data, name):
    lines = csharp_data["expected"][name]
    assert csharp_data["dumps"][name]["width"] == spans.width(lines)


@pytest.mark.toolchain
def test_double_width_and_long_line_premises(csharp_data):
    wideterm_lines = csharp_data["dumps"]["font_wideterm"]["lines"]
    char_count = sum(len(span[0]) for line in wideterm_lines for span in line)
    width = csharp_data["dumps"]["font_wideterm"]["width"]
    assert width == spans.width(csharp_data["expected"]["font_wideterm"])
    assert width > char_count
    long_text = SYNTHETIC_LINES[2][0].text
    assert len(long_text.encode("utf-8")) > 4095
    assert csharp_data["dumps"]["synthetic"]["lines"][2][0][0] == long_text
    assert csharp_data["dumps"]["no_lines"]["width"] == 0
    assert csharp_data["dumps"]["one_empty_line"]["lines"] == [[]]


@pytest.mark.toolchain
def test_art_is_independent_of_logo_txt_and_prints_exact_art(csharp_data, tmp_path):
    app = csharp_data["app"]
    lines = csharp_data["expected"]["standalone"]
    assert not list(tmp_path.iterdir())
    for env, depth in [
        ({"TERM": "xterm-256color", "COLORTERM": "truecolor"}, "truecolor"),
        ({"TERM": "xterm-256color"}, "256"),
    ]:
        code, out, err = app.run("standalone", env=env, terminal=True, cwd=tmp_path)
        assert (code, err) == (0, b"")
        assert out == expected_output(lines, depth)
    for env in [{"TERM": "xterm-256color", "NO_COLOR": "1"}, {"TERM": "dumb"}]:
        assert app.run("standalone", env=env, terminal=True, cwd=tmp_path) == (0, b"", b"")
