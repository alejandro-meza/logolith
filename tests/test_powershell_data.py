"""Data exposed by the PowerShell module written by `eject --format powershell`."""

import json
from pathlib import Path

import pytest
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
    run_program,
    without_command,
)
from powershell_tools import PowerShellProject, extract_between
from rich.cells import cell_len
from typer.testing import CliRunner

from logolith import art, colorize, sheet, spans
from logolith.cli import app

FIXTURE = Path(__file__).parent / "fixtures" / "eject" / "powershell_diagonal"
BOM = b"\xef\xbb\xbf"
runner = CliRunner()

QUOTE_LINES = [
    [
        spans.Span("\u2018\u2019\u201a\u201b'", (7, 8, 9), 232),
        spans.Span("'  ''  \u2018\u2019", (1, 2, 3), 16),
    ],
    [spans.Span("a\u2019b\u2018c\u2018d\u201be", (4, 5, 6), 17)],
    [spans.Span("\u2019\x00\u2018'\u201a\x07\u201b\u00a0", (10, 20, 30), 100)],
    [],
]

ARRAY_LINES = [
    [spans.Span("solo", (1, 2, 3), 4)],
    [],
    [spans.Span("x", (4, 5, 6), 7), spans.Span("yy", (8, 9, 10), 11)],
    [],
]

CONTROL_LINES = [
    [
        spans.Span(
            "\t\x00\x07\x1b[31m\x7f\u0085\u00a0\u200b\u202e\u2028\u2029\ufeff  ", (13, 14, 15), 234
        )
    ]
]

LONG_LINES = [
    [
        spans.Span("\u2588" + "0123456789abcdef??/" * 300, (1, 2, 3), 16),
        spans.Span(" tail  ", (4, 5, 6), 17),
    ],
    [],
]


def _as_data(lines):
    return [
        [{"Text": span.text, "Rgb": list(span.rgb), "Ansi256": span.ansi256} for span in line]
        for line in lines
    ]


def _assert_shape(data, line_count):
    assert isinstance(data["Lines"], list) and len(data["Lines"]) == line_count
    for line in data["Lines"]:
        assert isinstance(line, list), f"line is not an array: {type(line).__name__}"
        for span in line:
            assert isinstance(span["Text"], str)
            assert isinstance(span["Rgb"], list) and len(span["Rgb"]) == 3
            assert all(
                isinstance(value, int) and not isinstance(value, bool) for value in span["Rgb"]
            )
            assert isinstance(span["Ansi256"], int) and not isinstance(span["Ansi256"], bool)
    assert isinstance(data["Width"], int) and not isinstance(data["Width"], bool)


@pytest.fixture(scope="module")
def ps_data(tmp_path_factory):
    """One set of exported modules, dumped one process per case."""
    require_tool("pwsh")
    root = tmp_path_factory.mktemp("ps-data")
    project = PowerShellProject(root)
    cases = {}

    for mode in colorize.MODES:
        name = f"mode_{mode}"
        project.add_eject(name, font=FONT, mode=mode)
        cases[name] = (expected_lines(font=FONT, mode=mode), art.render("demo", FONT))

    default_target = root / "default_mode" / "logo.ps1"
    result = runner.invoke(
        app,
        [
            "eject",
            "demo",
            "--format",
            "powershell",
            "--colors",
            ",".join(COLORS),
            "--font",
            FONT,
            "-o",
            str(default_target),
            "--resource-out",
            str(default_target.parent / "logo.txt"),
        ],
    )
    assert result.exit_code == 0, result.output
    (default_target.parent / "logo.txt").unlink()
    project.modules["default_mode"] = default_target
    cases["default_mode"] = (
        expected_lines(font=FONT, mode=colorize.DEFAULT_MODE),
        art.render("demo", FONT),
    )

    modes = list(colorize.MODES)
    for index, font in enumerate(HARD_FONTS):
        mode = modes[index % len(modes)]
        name = f"font_{font}"
        project.add_eject(name, font=font, mode=mode)
        cases[name] = (expected_lines(font=font, mode=mode), art.render("demo", font))

    project.add_eject("wideterm", font="wideterm", mode="horizontal")
    cases["wideterm"] = (
        expected_lines(font="wideterm", mode="horizontal"),
        art.render("demo", "wideterm"),
    )

    project.add_eject("wideterm_zones", font="wideterm", mode="zones")
    cases["wideterm_zones"] = (
        expected_lines(font="wideterm", mode="zones"),
        art.render("demo", "wideterm"),
    )

    wordmark = "-n '`é' ##"
    weird_target = root / "weird_wordmark" / "logo.ps1"
    result = runner.invoke(
        app,
        [
            "eject",
            "--format",
            "powershell",
            "--font",
            "slant",
            "--mode",
            "noise",
            "--seed",
            "3",
            "--colors",
            ",".join(COLORS),
            "-o",
            str(weird_target),
            "--",
            wordmark,
        ],
    )
    assert result.exit_code == 0, result.output
    project.modules["weird_wordmark"] = weird_target
    weird_art = art.render(wordmark, "slant")
    cases["weird_wordmark"] = (spans.split(weird_art, COLORS, "noise", 3), weird_art)

    stdout_result = runner.invoke(
        app,
        [
            "eject",
            "demo",
            "--format",
            "powershell",
            "--colors",
            ",".join(COLORS),
            "--font",
            "wideterm",
            "--mode",
            "diagonal",
        ],
    )
    assert stdout_result.exit_code == 0
    stdout_target = root / "from_stdout" / "logo.ps1"
    stdout_target.parent.mkdir(parents=True, exist_ok=True)
    stdout_target.write_bytes(stdout_result.stdout_bytes)
    project.modules["from_stdout"] = stdout_target
    cases["from_stdout"] = (
        expected_lines(font="wideterm", mode="diagonal"),
        art.render("demo", "wideterm"),
    )

    for name, lines in (
        ("hard_lines", HARD_LINES),
        ("quotes", QUOTE_LINES),
        ("arrays", ARRAY_LINES),
        ("controls", CONTROL_LINES),
        ("long_line", LONG_LINES),
    ):
        project.add_spans(name, lines)
        cases[name] = (lines, None)

    project.build()
    return project, cases


def test_fixture_matches_eject_byte_for_byte(tmp_path):
    output = tmp_path / "logo.ps1"
    assert eject("powershell", output).exit_code == 0
    assert_same_export(output, FIXTURE / "logo.ps1")
    assert (tmp_path / "README.md").read_bytes() == (FIXTURE / "README.md").read_bytes()


def test_file_and_stdout_start_with_one_bom(tmp_path):
    output = tmp_path / "logo.ps1"
    assert eject("powershell", output, font="wideterm").exit_code == 0
    in_file = output.read_bytes()
    assert in_file.startswith(BOM) and not in_file[len(BOM) :].startswith(BOM)
    assert in_file.count(BOM) == 1
    assert b"\r" not in in_file

    args = [
        "eject",
        "demo",
        "--format",
        "powershell",
        "--colors",
        ",".join(COLORS),
        "--font",
        "wideterm",
        "--mode",
        "diagonal",
    ]
    stdout_result = runner.invoke(app, args)
    assert stdout_result.exit_code == 0
    in_stdout = stdout_result.stdout_bytes
    assert in_stdout.startswith(BOM) and not in_stdout[len(BOM) :].startswith(BOM)
    assert in_stdout.count(BOM) == 1
    assert b"\r" not in in_stdout
    assert without_command(in_stdout.decode("utf-8-sig")) == without_command(
        in_file.decode("utf-8-sig")
    )
    assert "\ufeff" not in in_stdout.decode("utf-8-sig")


@pytest.mark.parametrize(
    "option", [["--runtime"], ["--package", "demo_cli"], ["--resource-rel", "logo/logo.txt"]]
)
def test_python_only_options_are_rejected_without_files(tmp_path, option):
    result = eject("powershell", tmp_path / "logo.ps1", *option)
    assert result.exit_code == 1
    message = " ".join(result.stderr.split())
    assert option[0] in message and "--format powershell" in message
    assert not list(tmp_path.iterdir())


@pytest.mark.toolchain
@pytest.mark.parametrize(
    "key",
    [
        *[f"mode_{mode}" for mode in colorize.MODES],
        "default_mode",
        *[f"font_{font}" for font in HARD_FONTS],
        "wideterm",
        "wideterm_zones",
        "weird_wordmark",
        "from_stdout",
        "hard_lines",
        "quotes",
        "arrays",
        "controls",
        "long_line",
    ],
)
def test_get_logo_returns_exact_spans_and_width(ps_data, key):
    project, cases = ps_data
    expected, art_text = cases[key]
    data = project.data(key)
    _assert_shape(data, len(expected))
    assert data["Lines"] == _as_data(expected)
    assert data["Width"] == spans.width(expected)

    if art_text is not None:
        joined = ["".join(span["Text"] for span in line) for line in data["Lines"]]
        assert joined == art_text.split("\n")
        assert data["Width"] == max(cell_len(line) for line in art_text.split("\n"))
    if key in ("wideterm", "wideterm_zones", "from_stdout"):
        text = "".join(span["Text"] for line in data["Lines"] for span in line)
        assert len(data["Lines"]) == 1
        assert cell_len(text) > len(text) and data["Width"] == cell_len(text)


@pytest.mark.toolchain
def test_one_span_and_empty_lines_stay_arrays(ps_data):
    project, _ = ps_data
    data = project.data("arrays")
    _assert_shape(data, 4)
    assert [len(line) for line in data["Lines"]] == [1, 0, 2, 0]
    assert data["Lines"][0][0]["Text"] == "solo"
    assert data["Lines"][1] == [] and data["Lines"][3] == []

    one_line = project.data("wideterm")
    assert isinstance(one_line["Lines"], list) and len(one_line["Lines"]) == 1
    assert isinstance(one_line["Lines"][0], list) and len(one_line["Lines"][0]) >= 1

    single_span = project.data("wideterm_zones")
    assert isinstance(single_span["Lines"], list) and len(single_span["Lines"]) == 1
    assert isinstance(single_span["Lines"][0], list) and len(single_span["Lines"][0]) == 1


@pytest.mark.toolchain
def test_typographic_quotes_match_expected_text(ps_data):
    project, _ = ps_data
    data = project.data("quotes")
    assert ["".join(span["Text"] for span in line) for line in data["Lines"]] == [
        "".join(span.text for span in line) for line in QUOTE_LINES
    ]
    assert data["Lines"] == _as_data(QUOTE_LINES)


@pytest.mark.toolchain
@pytest.mark.parametrize("depth", ["truecolor", "256"])
def test_program_can_draw_from_data_without_show_logo(ps_data, tmp_path, depth):
    project, cases = ps_data
    target = project.modules["default_mode"]
    assert not (target.parent / "logo.txt").exists()
    literal_path = "'" + str(target).replace("'", "''") + "'"
    color = (
        "2;$($span.Rgb[0]);$($span.Rgb[1]);$($span.Rgb[2])m"
        if depth == "truecolor"
        else "5;$($span.Ansi256)m"
    )
    script = f"""
. {literal_path}
$logo = Get-Logo
$sb = [System.Text.StringBuilder]::new()
$esc = [char]27
foreach ($line in $logo.Lines) {{
    foreach ($span in $line) {{
        [void]$sb.Append("${{esc}}[1;38;{color}$($span.Text)")
    }}
    [void]$sb.Append("${{esc}}[0m`n")
}}
$bytes = [System.Text.Encoding]::UTF8.GetBytes($sb.ToString())
$stream = [Console]::OpenStandardOutput()
$stream.Write($bytes, 0, $bytes.Length)
$stream.Flush()
"""
    code, out, err = run_program(
        [project.pwsh, "-NoLogo", "-NoProfile", "-Command", script],
        tmp_path,
        {"TERM": "xterm-256color"},
        terminal=False,
    )
    assert (code, err) == (0, b"")
    assert out == expected_output(cases["default_mode"][0], depth)


@pytest.mark.toolchain
def test_dump_works_from_another_directory_without_logo_txt(ps_data, tmp_path):
    project, cases = ps_data
    for name in ("default_mode", "font_slant", "wideterm"):
        assert not (project.modules[name].parent / "logo.txt").exists()
    code, out, err = run_program(
        project.command("dump", "font_slant"), tmp_path, {}, terminal=False
    )
    assert (code, err) == (0, b"")
    data = json.loads(extract_between(out).decode("utf-8"))
    assert data["Lines"] == _as_data(cases["font_slant"][0])


@pytest.mark.toolchain
def test_manifest_variant_respects_font_colors_mode_and_seed(tmp_path):
    manifest = tmp_path / "manifest.json"
    args = [
        "sheet",
        "demo",
        "--color",
        "#2563eb",
        "--font",
        "smblock",
        "--font",
        "slant",
        "--mode",
        "noise",
        "--seed",
        "7",
        "--no-color",
        "--manifest",
        str(manifest),
    ]
    assert runner.invoke(app, args).exit_code == 0
    wordmark, variants = sheet.read_manifest(manifest)
    variant = next(item for item in variants if item.font == "slant")
    assert variant.mode == "noise"

    target = tmp_path / "logo" / "logo.ps1"
    eject_args = [
        "eject",
        "--format",
        "powershell",
        "--manifest",
        str(manifest),
        "--pick",
        str(variant.n),
    ]
    first = CliRunner().invoke(app, [*eject_args, "-o", str(target)])
    assert first.exit_code == 0, first.output
    first_bytes = target.read_bytes()
    second = CliRunner().invoke(app, [*eject_args, "-o", str(target)])
    assert second.exit_code == 0
    assert target.read_bytes() == first_bytes
    (target.parent / "logo.txt").unlink(missing_ok=True)

    project = PowerShellProject(tmp_path / "runner")
    project.modules["variant"] = target
    project.build()

    expected = spans.split(
        art.render(wordmark, variant.font),
        variant.gradient_left_to_right,
        variant.mode,
        variant.seed or 0,
    )
    data = project.data("variant")
    _assert_shape(data, len(expected))
    assert data["Lines"] == _as_data(expected)
    assert data["Width"] == spans.width(expected)
    assert ["".join(span["Text"] for span in line) for line in data["Lines"]] == art.render(
        wordmark, variant.font
    ).split("\n")
