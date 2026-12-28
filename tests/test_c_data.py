"""The data exposed by `eject --format c` (logo.h for C and C++)."""

import json
import re
import shutil
from pathlib import Path

import pytest
from c_tools import build_program, eject_module, implementation_unit, write_module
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
from typer.testing import CliRunner

from logolith import art, c_scaffold, colorize, spans
from logolith.cli import app

FIXTURE = Path(__file__).parent / "fixtures" / "eject" / "c_diagonal"
runner = CliRunner()

#: Reads `logo_lines` and `LOGO_WIDTH` directly, and calls the two output functions on request.
#: Default output is one ASCII row per logo line: spans separated by `;`, each as
#: `r,g,b,ansi256,hex(utf8 bytes)` so control characters and line separators stay on one row.
DUMP_MAIN = r"""
#include <stdio.h>
#include <string.h>

#include "logo.h"

static int dump_spans(void) {
    const size_t logo_count = (size_t)LOGO_LINE_COUNT;
    size_t logo_i, logo_j;
    for (logo_i = 0; logo_i < logo_count; logo_i++) {
        const logo_line *logo_line_ptr = &logo_lines[logo_i];
        for (logo_j = 0; logo_j < logo_line_ptr->count; logo_j++) {
            const logo_span *logo_p = &logo_line_ptr->spans[logo_j];
            const unsigned char *logo_b = (const unsigned char *)logo_p->text;
            if (logo_j > 0) {
                putchar(';');
            }
            printf("%u,%u,%u,%u,", (unsigned int)logo_p->rgb[0],
                   (unsigned int)logo_p->rgb[1], (unsigned int)logo_p->rgb[2],
                   (unsigned int)logo_p->ansi256);
            while (*logo_b != 0) {
                printf("%02x", (unsigned int)*logo_b);
                logo_b++;
            }
        }
        putchar('\n');
    }
    return 0;
}

int main(int argc, char **argv) {
    if (sizeof(logo_lines) / sizeof(logo_lines[0]) !=
        (size_t)(LOGO_LINE_COUNT > 0 ? LOGO_LINE_COUNT : 1)) {
        return 2;
    }
    if (argc > 1 && strcmp(argv[1], "w") == 0) {
        printf("%d\n", LOGO_WIDTH);
        return 0;
    }
    if (argc > 1 && strcmp(argv[1], "t") == 0) {
        logo_write(stdout, 1);
        return 0;
    }
    if (argc > 1 && strcmp(argv[1], "a") == 0) {
        logo_write(stdout, 0);
        return 0;
    }
    if (argc > 1 && strcmp(argv[1], "p") == 0) {
        logo_print();
        return 0;
    }
    return dump_spans();
}
"""


def plain_spans(lines: list[list[spans.Span]]) -> list:
    return [[(s.text, s.rgb, s.ansi256) for s in line] for line in lines]


def parse_dump(raw: bytes) -> list:
    text = raw.decode("ascii")
    assert text == "" or text.endswith("\n"), raw[:200]
    rows = []
    for line in text.split("\n")[:-1] if text else []:
        row = []
        for item in line.split(";") if line else []:
            red, green, blue, ansi256, hex_text = item.split(",")
            text_span = bytes.fromhex(hex_text).decode("utf-8")
            row.append((text_span, (int(red), int(green), int(blue)), int(ansi256)))
        rows.append(row)
    return rows


def build_dump(
    directory: Path,
    *,
    cxx: bool = False,
    std: str | None = None,
    compiler: str | None = None,
    extra_flags: tuple[str, ...] = (),
) -> list[str]:
    ext = ".cpp" if cxx else ".c"
    define = "" if "-DLOGO_IMPLEMENTATION" in extra_flags else "#define LOGO_IMPLEMENTATION\n"
    return build_program(
        directory,
        {f"main{ext}": f"{define}{DUMP_MAIN}"},
        cxx=cxx,
        std=std,
        compiler=compiler,
        extra_flags=extra_flags,
    )


def check_program_data(
    command: list[str],
    cwd: Path,
    lines: list[list[spans.Span]],
) -> None:
    expected_plain = plain_spans(lines)
    code, out, errors = run_program(command, cwd, {}, terminal=False)
    assert (code, errors) == (0, b"")
    assert parse_dump(out) == expected_plain

    code, out, errors = run_program([*command, "w"], cwd, {}, terminal=False)
    assert (code, out, errors) == (0, f"{spans.width(lines)}\n".encode(), b"")

    # `logo_write` must write to its FILE * regardless of terminal and environment.
    hostile_env = {"NO_COLOR": "1", "TERM": "dumb", "COLORTERM": ""}
    for arg, depth in (("t", "truecolor"), ("a", "256")):
        actual = run_program([*command, arg], cwd, hostile_env, terminal=False)
        assert actual == (0, expected_output(lines, depth), b"")


def art_text(lines: list[list[spans.Span]]) -> str:
    return "\n".join("".join(s.text for s in line) for line in lines)


def test_matches_versioned_fixture(tmp_path):
    output = tmp_path / "logo" / "logo.h"
    assert eject("c", output).exit_code == 0
    assert_same_export(output, FIXTURE / "logo.h")
    assert (output.parent / "README.md").read_bytes() == (FIXTURE / "README.md").read_bytes()
    assert {path.name for path in FIXTURE.iterdir()} == {"logo.h", "README.md"}

    raw = output.read_bytes()
    text = raw.decode("ascii")
    assert "\r" not in text
    assert text.endswith("\n") and not text.endswith("\n\n")


def test_module_literal_escapes_are_ascii_and_bounded():
    special = [
        [spans.Span('??/ " \\ \x01\u2588f\U0001f600', (1, 2, 3), 4)],
        [spans.Span("*/ ends\\", (255, 255, 255), 255)],
        [spans.Span("plain ASCII art", (0, 0, 0), 0)],
        [],
    ]
    source = c_scaffold.build_module(special, mode="noise", colors=["#112233"])
    assert source.encode("ascii")
    assert "??" not in source
    assert '\\"' in source and "\\\\" in source and "\\?" in source
    literals = re.findall(r'"((?:[^"\\]|\\.)*)"', source)
    tokens = [
        token
        for literal in literals
        for token in re.findall(r"\\[0-7]{1,3}|\\.|[^\\]", literal)
        if token.startswith("\\") and token[-1] in "01234567"
    ]
    assert tokens and all(len(token) == 4 for token in tokens)
    # Lines with `*/`, `??` or a trailing backslash get no readable comment; plain ones do.
    assert "/* plain ASCII art */" in source
    assert "/* ??" not in source and "ends\\ */" not in source


@pytest.mark.toolchain
@pytest.mark.parametrize("mode", list(colorize.MODES))
def test_five_modes_preserve_data_colors_and_width(tmp_path, mode):
    directory = tmp_path / mode
    eject_module(directory, mode=mode)
    command = build_dump(directory, extra_flags=("-DLOGO_IMPLEMENTATION",))

    expected = expected_lines(mode=mode)
    check_program_data(command, directory, expected)
    assert art_text(expected) == art.render("demo", FONT)


@pytest.mark.toolchain
@pytest.mark.parametrize("font", HARD_FONTS)
def test_hard_fonts_preserve_data_and_width(tmp_path, font):
    directory = tmp_path / font
    eject_module(directory, font=font)
    command = build_dump(directory)

    expected = expected_lines(font=font)
    check_program_data(command, directory, expected)
    assert art_text(expected) == art.render("demo", font)


@pytest.mark.toolchain
@pytest.mark.parametrize("cxx", [False, True])
def test_wideterm_reports_columns_not_codepoints_or_bytes(tmp_path, cxx):
    directory = tmp_path / ("cxx" if cxx else "c")
    eject_module(directory, font="wideterm")
    command = build_dump(directory, cxx=cxx)

    expected = expected_lines(font="wideterm")
    expected_width = spans.width(expected)
    rows = ["".join(s.text for s in line) for line in expected]
    assert expected_width > max(len(row) for row in rows)
    assert expected_width != max(len(row.encode("utf-8")) for row in rows)
    check_program_data(command, directory, expected)


@pytest.mark.toolchain
@pytest.mark.parametrize(
    ("compiler", "cxx", "std"),
    [
        ("gcc", False, "c99"),
        ("g++", True, "c++11"),
        ("clang", False, "c99"),
        ("clang++", True, "c++11"),
    ],
)
def test_hard_lines_round_trip_in_c_and_cpp(tmp_path, compiler, cxx, std):
    require_tool(compiler)
    directory = tmp_path / compiler.replace("+", "p")
    path = write_module(directory, HARD_LINES)
    source = path.read_bytes().decode("ascii")
    assert "??" not in source

    command = build_dump(directory, compiler=compiler, cxx=cxx, std=std)
    check_program_data(command, directory, HARD_LINES)
    code, out, errors = run_program(command, directory, {}, terminal=False)
    assert (code, errors) == (0, b"")
    rows = ["".join(part[0] for part in row) for row in parse_dump(out)]
    assert "\n".join(rows) == art_text(HARD_LINES)


@pytest.mark.toolchain
@pytest.mark.parametrize(("cxx", "std"), [(False, "c99"), (True, "c++11")])
def test_trigraphs_hex_digits_and_comment_enders(tmp_path, cxx, std):
    trigraphs = "??=??/??'??(??)??!??<??>??/"
    rows = [
        [spans.Span(trigraphs, (1, 2, 3), 16)],
        [spans.Span("??", (4, 5, 6), 17), spans.Span("/", (7, 8, 9), 18)],
        [
            spans.Span("\u2588abcdef0123456789", (10, 11, 12), 19),
            spans.Span("face07", (13, 14, 15), 20),
        ],
        [spans.Span("\u2588", (1, 1, 1), 1), spans.Span("9876543210abcdef", (2, 2, 2), 2)],
        [spans.Span("\u00e9" + "0" * 30 + "\u2588" + "7" * 30, (3, 3, 3), 3)],
        [spans.Span("tail\\", (5, 5, 5), 5)],
        [spans.Span("\\", (6, 6, 6), 6)],
        [spans.Span("\\\\", (7, 7, 7), 7)],
        [
            spans.Span("/*", (8, 8, 8), 8),
            spans.Span("*/", (9, 9, 9), 9),
            spans.Span("/**/", (10, 10, 10), 10),
        ],
        [spans.Span("// #if 0 \\n", (11, 11, 11), 11)],
        [],
    ]
    directory = tmp_path / ("cxx" if cxx else "c99")
    write_module(directory, rows)
    source = (directory / "logo.h").read_text(encoding="ascii")
    assert "??" not in source
    assert "/* /*" not in source and "/* */" not in source

    command = build_dump(directory, cxx=cxx, std=std, extra_flags=("-Wtrigraphs", "-Wcomment"))
    check_program_data(command, directory, rows)


@pytest.mark.toolchain
@pytest.mark.parametrize(
    ("font", "wordmark"),
    [("electronic", "W" * 120), ("dos_rebel", "W" * 200)],
)
@pytest.mark.parametrize("cxx", [False, True])
def test_art_lines_longer_than_4095_bytes(tmp_path, font, wordmark, cxx):
    directory = tmp_path / f"{font}-{int(cxx)}"
    output = directory / "logo.h"
    colors = ["#2563eb"]
    result = runner.invoke(
        app,
        [
            "eject",
            wordmark,
            "--format",
            "c",
            "--font",
            font,
            "--mode",
            "diagonal",
            "--colors",
            ",".join(colors),
            "-o",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output

    expected = spans.split(art.render(wordmark, font), colors, "diagonal")
    longest = max(sum(len(s.text.encode("utf-8")) for s in line) for line in expected)
    assert longest > 4095

    source = output.read_text(encoding="ascii")
    literals = re.findall(r'"((?:[^"\\]|\\.)*)"', source)
    assert max(len(literal) for literal in literals) < 4095
    assert '"\n     "' in source  # a span split into adjacent string literals

    command = build_dump(directory, cxx=cxx)
    check_program_data(command, directory, expected)


@pytest.mark.toolchain
@pytest.mark.parametrize(
    "rows",
    [
        [],
        [[], [], []],
        [
            [spans.Span("", (0, 0, 0), 0), spans.Span("\x1b[31m", (255, 255, 255), 255)],
            [spans.Span("\x7f\x80\x7ff\u07ff\u0800\uffff\U00010000\U0010ffff", (12, 34, 56), 231)],
        ],
    ],
    ids=["no-lines", "empty-lines", "boundary-codepoints"],
)
def test_empty_lines_and_boundary_values(tmp_path, rows):
    write_module(tmp_path, rows)
    command = build_dump(tmp_path)
    check_program_data(command, tmp_path, rows)


@pytest.mark.toolchain
@pytest.mark.parametrize(
    ("compiler", "cxx", "std"),
    [("gcc", False, "c99"), ("g++", True, "c++11")],
)
def test_multiple_translation_units_share_the_header(tmp_path, compiler, cxx, std):
    require_tool(compiler)
    ext = ".cpp" if cxx else ".c"
    eject_module(tmp_path)
    cross_check = (
        "    size_t logo_total = 0, logo_i;\n"
        "    const size_t logo_count = (size_t)LOGO_LINE_COUNT;\n"
        "    for (logo_i = 0; logo_i < logo_count; logo_i++) {\n"
        "        logo_total += logo_lines[logo_i].count;\n"
        "    }\n"
        "    if (other_span_total() != logo_total) {\n"
        "        return 3;\n"
        "    }\n"
    )
    sources = {
        f"impl{ext}": implementation_unit() + '#include "logo.h"\n',
        f"other{ext}": (
            '#include "logo.h"\n#include "logo.h"\n'
            "size_t other_span_total(void) {\n"
            "    size_t logo_total = 0, logo_i;\n"
            "    for (logo_i = 0; logo_i < (size_t)LOGO_LINE_COUNT; logo_i++) {\n"
            "        logo_total += logo_lines[logo_i].count;\n"
            "    }\n"
            "    return logo_total;\n"
            "}\n"
        ),
        f"main{ext}": (
            '#include "logo.h"\nsize_t other_span_total(void);\n'
            + DUMP_MAIN.replace(
                "int main(int argc, char **argv) {",
                "int main(int argc, char **argv) {\n" + cross_check,
            )
        ),
    }
    command = build_program(tmp_path, sources, compiler=compiler, cxx=cxx, std=std)
    check_program_data(command, tmp_path, expected_lines())


@pytest.mark.toolchain
def test_art_is_independent_of_logo_txt(tmp_path):
    export_dir = tmp_path / "export"
    eject_module(export_dir, font="slant", mode="zones")
    (export_dir / "logo.txt").unlink()

    standalone = tmp_path / "standalone"
    standalone.mkdir()
    shutil.copyfile(export_dir / "logo.h", standalone / "logo.h")
    assert not (standalone / "logo.txt").exists()

    command = build_dump(standalone)
    expected = expected_lines(font="slant", mode="zones")
    truecolor = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    assert run_program([*command, "p"], standalone, truecolor) == (
        0,
        expected_output(expected, "truecolor"),
        b"",
    )
    assert run_program([*command, "p"], standalone, {"TERM": "xterm-256color"}) == (
        0,
        expected_output(expected, "256"),
        b"",
    )


@pytest.mark.toolchain
def test_default_mode_is_the_python_default(tmp_path):
    args = [
        "eject",
        "demo",
        "--format",
        "c",
        "--font",
        FONT,
        "--colors",
        ",".join(COLORS),
        "-o",
        str(tmp_path / "logo.h"),
    ]
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output
    assert colorize.DEFAULT_MODE != "diagonal"
    command = build_dump(tmp_path)
    check_program_data(command, tmp_path, expected_lines(mode=colorize.DEFAULT_MODE))


@pytest.mark.toolchain
def test_manifest_variant_exports_its_font_colors_mode_and_seed(tmp_path):
    manifest = tmp_path / "manifest.json"
    sheet_args = [
        "sheet",
        "demo",
        "--color",
        "#2563eb",
        "--font",
        "slant",
        "--no-color",
        "--color",
        "#ea580c",
        "--mode",
        "noise",
        "--seed",
        "11",
        "--manifest",
        str(manifest),
    ]
    assert runner.invoke(app, sheet_args).exit_code == 0
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert len(data["variants"]) >= 2
    variant = data["variants"][1]

    out = tmp_path / "logo" / "logo.h"
    eject_args = [
        "eject",
        "--format",
        "c",
        "--manifest",
        str(manifest),
        "--pick",
        "2",
        "-o",
        str(out),
        "--resource-out",
        str(out.parent / "logo.txt"),
        "--readme-out",
        str(out.parent / "README.md"),
    ]
    chosen = runner.invoke(app, eject_args)
    assert chosen.exit_code == 0, chosen.output
    first = out.read_bytes()
    assert runner.invoke(app, eject_args).exit_code == 0
    assert out.read_bytes() == first

    explicit_out = tmp_path / "explicit" / "logo.h"
    explicit_args = [
        "eject",
        data["wordmark"],
        "--format",
        "c",
        "--font",
        variant["font"],
        "--mode",
        variant["mode"],
        "--seed",
        str(variant["seed"]),
        "--colors",
        ",".join(variant["gradient_left_to_right"]),
        "-o",
        str(explicit_out),
        "--resource-out",
        str(explicit_out.parent / "logo.txt"),
        "--readme-out",
        str(explicit_out.parent / "README.md"),
    ]
    explicit = runner.invoke(app, explicit_args)
    assert explicit.exit_code == 0, explicit.output
    assert without_command(out.read_text(encoding="utf-8")) == without_command(
        explicit_out.read_text(encoding="utf-8")
    )

    expected = spans.split(
        art.render(data["wordmark"], variant["font"]),
        variant["gradient_left_to_right"],
        variant["mode"],
        variant["seed"],
    )
    assert variant["gradient_left_to_right"] != COLORS
    command = build_dump(out.parent)
    check_program_data(command, out.parent, expected)


@pytest.mark.toolchain
def test_noise_seed_and_custom_colors_reach_the_data(tmp_path):
    seed7 = tmp_path / "seed7"
    seed8 = tmp_path / "seed8"
    assert eject("c", seed7 / "logo.h", "--seed", "7", mode="noise").exit_code == 0
    assert eject("c", seed8 / "logo.h", "--seed", "8", mode="noise").exit_code == 0

    command7 = build_dump(seed7)
    command8 = build_dump(seed8)
    code, out7, _ = run_program(command7, seed7, {}, terminal=False)
    assert code == 0
    code, out8, _ = run_program(command8, seed8, {}, terminal=False)
    assert code == 0
    assert parse_dump(out7) == plain_spans(expected_lines(mode="noise", seed=7))
    assert out7 != out8

    custom_colors = ["#112233", "#a1b2c3"]
    custom_dir = tmp_path / "custom"
    result = runner.invoke(
        app,
        [
            "eject",
            "demo",
            "--format",
            "c",
            "--colors",
            ",".join(custom_colors),
            "--font",
            FONT,
            "--mode",
            "horizontal",
            "-o",
            str(custom_dir / "logo.h"),
        ],
    )
    assert result.exit_code == 0, result.output
    expected_custom = spans.split(art.render("demo", FONT), custom_colors, "horizontal")
    assert plain_spans(expected_custom) != plain_spans(expected_lines(mode="horizontal"))
    check_program_data(build_dump(custom_dir), custom_dir, expected_custom)


@pytest.mark.parametrize(
    "option", [["--runtime"], ["--package", "demo_cli"], ["--resource-rel", "logo/logo.txt"]]
)
def test_rejects_options_exclusive_to_python(tmp_path, option):
    result = eject("c", tmp_path / "logo.h", *option)
    assert result.exit_code == 1
    message = " ".join(result.stderr.split())
    assert option[0] in message
    assert "--format c" in message
    assert not list(tmp_path.iterdir())
