"""The C and C++ integration guide and the examples it ships, built and run as written."""

import re
from pathlib import Path

import pytest
from c_tools import build_program, implementation_unit
from native_export import eject, expected_lines, expected_output, require_tool, run_program

from logolith import c_scaffold, spans
from logolith.scaffold import PROJECT_URL

FIXTURE = Path(__file__).parent / "fixtures" / "eject" / "c_diagonal"
TRUECOLOR = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
COLOR256 = {"TERM": "xterm-256color"}


def c_blocks(guide: str) -> list[str]:
    return re.findall(r"```c\n(.*?)```", guide, flags=re.S)


def export_project(directory: Path) -> str:
    """Export under `src/`, remove `logo.txt`, and return the guide text."""
    result = eject("c", directory / "src" / "logo.h")
    assert result.exit_code == 0, result.output
    (directory / "src" / "logo.txt").unlink()
    return (directory / "src" / "README.md").read_text(encoding="utf-8")


def test_readme_covers_the_integration_contract():
    guide = c_scaffold.build_readme()
    assert f"Generated with [logolith]({PROJECT_URL})" in guide
    for text in (
        "`logo.h`",
        "src/logo.h",
        "`logo.txt`",
        "`LOGO_IMPLEMENTATION`",
        "`logo_print()`",
        "`logo_write(",
        "`logo_lines`",
        "`LOGO_WIDTH`",
        "`LOGO_LINE_COUNT`",
        "C99",
        "C++11",
        "/std:c11",
        "-std=c99",
        "-std=c11",
        "firmware",
        "serial",
        "Strict ISO C",
        "classic Windows console",
        "trailing spaces",
        "many fonts end with a line",
    ):
        assert text in guide
    for variable in ("NO_COLOR", "TERM", "COLORTERM", "WT_SESSION", "TERM_PROGRAM"):
        assert f"`{variable}`" in guide
    assert "## Generating it again" not in guide

    fenced = re.findall(r"```(\w+)\n(.*?)```", guide, flags=re.S)
    assert [language for language, _ in fenced] == ["c", "c"]
    assert "int main(void)" in fenced[0][1] and "logo_print();" in fenced[0][1]
    assert "int main(void)" in fenced[1][1] and "logo_lines" in fenced[1][1]


def test_eject_writes_the_versioned_guide(tmp_path):
    assert eject("c", tmp_path / "logo.h").exit_code == 0
    readme = tmp_path / "README.md"
    assert readme.read_bytes() == (FIXTURE / "README.md").read_bytes()
    guide = readme.read_text(encoding="utf-8")
    assert "\r" not in guide
    assert guide.endswith("\n") and not guide.endswith("\n\n")
    assert "## Generating it again\n\nThe exact command is at the top of `logo.h`." in guide


@pytest.mark.toolchain
@pytest.mark.parametrize("cxx", [False, True])
def test_guide_examples_build_and_run_as_c_and_cpp(tmp_path, cxx):
    require_tool("c++" if cxx else "cc")
    guide = export_project(tmp_path)
    print_code, draw_code = c_blocks(guide)
    suffix = ".cpp" if cxx else ".c"
    flags = ("-Isrc", "-pedantic-errors")
    main_name, draw_name = "main" + suffix, "draw" + suffix

    print_cmd = build_program(tmp_path, {main_name: print_code}, cxx=cxx, extra_flags=flags)
    draw_cmd = build_program(
        tmp_path, {draw_name: draw_code}, cxx=cxx, extra_flags=flags, name="draw"
    )
    expected = expected_lines()

    assert run_program(print_cmd, tmp_path, TRUECOLOR) == (
        0,
        expected_output(expected, "truecolor"),
        b"",
    )
    assert run_program(print_cmd, tmp_path, COLOR256) == (
        0,
        expected_output(expected, "256"),
        b"",
    )
    assert run_program(print_cmd, tmp_path, TRUECOLOR, terminal=False) == (0, b"", b"")
    for env in ({"TERM": "xterm-256color", "NO_COLOR": "1"}, {"TERM": "dumb"}, {}):
        assert run_program(print_cmd, tmp_path, env) == (0, b"", b"")

    assert run_program(draw_cmd, tmp_path, {}, terminal=False) == (
        0,
        expected_output(expected, "truecolor"),
        b"",
    )


@pytest.mark.toolchain
@pytest.mark.parametrize("cxx", [False, True])
def test_other_units_include_without_implementation_macro(tmp_path, cxx):
    require_tool("c++" if cxx else "cc")
    assert eject("c", tmp_path / "logo.h").exit_code == 0
    suffix = ".cpp" if cxx else ".c"
    impl_name, main_name = "impl" + suffix, "main" + suffix
    sources = {
        impl_name: implementation_unit("logo.h"),
        main_name: '#include "logo.h"\n\nint main(void) {\n    logo_print();\n    return 0;\n}\n',
    }
    command = build_program(tmp_path, sources, cxx=cxx, extra_flags=("-pedantic-errors",))
    assert run_program(command, tmp_path, TRUECOLOR) == (
        0,
        expected_output(expected_lines(), "truecolor"),
        b"",
    )


@pytest.mark.toolchain
@pytest.mark.parametrize(("flag", "depth"), [(0, "256"), (1, "truecolor")])
def test_logo_write_and_width_claims(tmp_path, flag, depth):
    require_tool("cc")
    assert eject("c", tmp_path / "logo.h").exit_code == 0
    source = (
        "#define LOGO_IMPLEMENTATION\n"
        '#include "logo.h"\n\n'
        "int main(int argc, char **argv) {\n"
        "    if (argc > 1 && argv[1][0] == 'w') {\n"
        '        printf("%d\\n", LOGO_WIDTH);\n'
        "        return 0;\n"
        "    }\n"
        f"    logo_write(stdout, {flag});\n"
        "    return 0;\n"
        "}\n"
    )
    command = build_program(tmp_path, {"main.c": source}, extra_flags=("-pedantic-errors",))
    assert run_program(command, tmp_path, {}, terminal=False) == (
        0,
        expected_output(expected_lines(), depth),
        b"",
    )
    assert run_program([*command, "width"], tmp_path, {}, terminal=False) == (
        0,
        f"{spans.width(expected_lines())}\n".encode(),
        b"",
    )
