"""Compiler integration of the C/C++ header written by `eject --format c`."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Sequence
from functools import cache
from pathlib import Path

import pytest
from c_tools import (
    STRICT_FLAGS,
    build_program,
    eject_module,
    implementation_unit,
    write_module,
)
from native_export import (
    HARD_LINES,
    TERMINALS,
    expected_lines,
    expected_output,
    require_tool,
    run_program,
)

C_STANDARDS = ("c99", "c11", "c17", "c23")
CXX_STANDARDS = ("c++11", "c++17", "c++20", "c++23")

SYSTEM_HEADERS_BEFORE = """#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifndef _WIN32
#include <unistd.h>
#endif
"""

CONSUMER_CHECK = """#ifdef __cplusplus
extern "C"
#endif
int {name}(void) {{
    const int logo_width = LOGO_WIDTH;
    size_t logo_i;
    if (logo_width <= 0 || LOGO_LINE_COUNT <= 0) {{
        return 1;
    }}
    for (logo_i = 0; logo_i < (size_t)LOGO_LINE_COUNT; logo_i++) {{
        const logo_line *logo_line_p = &logo_lines[logo_i];
        if (logo_line_p->count == 0 || logo_line_p->spans == NULL) {{
            return 2;
        }}
        if (logo_line_p->spans[0].text == NULL || logo_line_p->spans[0].text[0] == '\\0') {{
            return 3;
        }}
    }}
    return 0;
}}
"""


@cache
def _supports_std(tool: str, std: str) -> bool:
    compiler = require_tool(tool)
    language = "c++" if tool.endswith("++") else "c"
    result = subprocess.run(
        [compiler, f"-std={std}", "-x", language, "-fsyntax-only", "-"],
        input=b"",
        capture_output=True,
        timeout=60,
    )
    return result.returncode == 0


def _require_std(tool: str, std: str) -> None:
    require_tool(tool)
    if not _supports_std(tool, std):
        pytest.skip(f"{tool} does not support -std={std}")


def _compile_separately(
    directory: Path,
    sources: dict[str, str],
    *,
    c_compiler: str,
    cxx_compiler: str | None = None,
    std_c: str = "c99",
    std_cxx: str = "c++11",
    extra_flags: Sequence[str] = (),
) -> list[Path]:
    """Compile each source into its own object file; fail on any warning."""
    objects: list[Path] = []
    for relative, code in sources.items():
        path = directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(code.encode("utf-8"))
        is_cxx = path.suffix in (".cpp", ".cc", ".cxx")
        tool = require_tool(cxx_compiler if (is_cxx and cxx_compiler) else c_compiler)
        command = [
            tool,
            f"-std={std_cxx if is_cxx else std_c}",
            "-x",
            "c++" if is_cxx else "c",
            *STRICT_FLAGS,
            *extra_flags,
            "-I",
            str(directory),
            "-c",
            str(path),
            "-o",
            str(path.with_suffix(".o")),
        ]
        result = subprocess.run(command, cwd=directory, capture_output=True, text=True, timeout=180)
        assert result.returncode == 0, f"{command}\n{result.stdout}{result.stderr}"
        assert result.stderr == "", result.stderr
        objects.append(path.with_suffix(".o"))
    return objects


def _link(
    objects: list[Path],
    directory: Path,
    *,
    linker: str,
    name: str = "program",
    extra_flags: Sequence[str] = (),
) -> subprocess.CompletedProcess[bytes]:
    tool = require_tool(linker)
    binary = directory / (name + (".exe" if sys.platform == "win32" else ""))
    command = [tool, *(str(obj) for obj in objects), *extra_flags, "-o", str(binary)]
    result = subprocess.run(command, cwd=directory, capture_output=True, timeout=180)
    return result


@pytest.mark.toolchain
@pytest.mark.parametrize(
    ("tool", "std"),
    [
        *[(tool, std) for tool in ("gcc", "clang") for std in C_STANDARDS],
        *[(tool, std) for tool in ("g++", "clang++") for std in CXX_STANDARDS],
    ],
)
@pytest.mark.parametrize("opt", ["-Os", "-O2"])
def test_standards_optimization_and_repeated_include(tmp_path, tool, std, opt):
    """Every declared C and C++ standard builds cleanly with -Os and -O2 and prints exactly."""
    _require_std(tool, std)
    eject_module(tmp_path)
    ext = "cpp" if tool.endswith("++") else "c"
    extern_decl = (
        'extern "C" int logo_check_other_unit(void);\n'
        if ext == "cpp"
        else "int logo_check_other_unit(void);\n"
    )
    main = (
        SYSTEM_HEADERS_BEFORE
        + "#define LOGO_IMPLEMENTATION\n"
        + '#include "logo.h"\n#include "logo.h"\n'
        + extern_decl
    )
    main += """
int main(int argc, char **argv) {
    if (logo_check_other_unit() != 0) {
        return 1;
    }
    if (argc > 1 && argv[1] != NULL) {
        logo_write(stdout, 0);
        return 0;
    }
    logo_print();
    return 0;
}
"""
    consumer = (
        SYSTEM_HEADERS_BEFORE
        + '#include "logo.h"\n#include "logo.h"\n'
        + CONSUMER_CHECK.format(name="logo_check_other_unit")
    )
    sources = {f"main.{ext}": main, f"other.{ext}": consumer}
    command = build_program(
        tmp_path, sources, cxx=ext == "cpp", std=std, extra_flags=[opt], compiler=tool
    )
    lines = expected_lines()
    case_index = C_STANDARDS.index(std) if std in C_STANDARDS else CXX_STANDARDS.index(std)
    env, depth = TERMINALS[(case_index + (0 if opt == "-Os" else 3)) % len(TERMINALS)]
    assert run_program(command, tmp_path, env, terminal=True) == (
        0,
        expected_output(lines, depth),
        b"",
    )
    serial_expected = expected_output(lines, "256")
    assert run_program([*command, "serial"], tmp_path, {"NO_COLOR": "1"}, terminal=False) == (
        0,
        serial_expected,
        b"",
    )


@pytest.mark.toolchain
@pytest.mark.parametrize("tool", ["gcc", "clang", "g++", "clang++"])
def test_late_implementation_include_and_unused_data(tmp_path, tool):
    """Using only logo_print (never the data) gives no warnings, even when
    LOGO_IMPLEMENTATION is defined after a first plain include."""
    cxx = tool.endswith("++")
    write_module(tmp_path, expected_lines())
    late_impl_main = (
        SYSTEM_HEADERS_BEFORE
        + '#include "logo.h"\n'
        + "#define LOGO_IMPLEMENTATION\n"
        + '#include "logo.h"\n#include "logo.h"\n'
        + """
int main(void) {
    logo_print();
    return 0;
}
"""
    )
    command = build_program(
        tmp_path,
        {f"main.{'cpp' if cxx else 'c'}": late_impl_main},
        cxx=cxx,
        std="c++11" if cxx else "c99",
        compiler=tool,
    )
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    assert run_program(command, tmp_path, env, terminal=True) == (
        0,
        expected_output(expected_lines(), "truecolor"),
        b"",
    )
    assert run_program(command, tmp_path, env, terminal=False) == (0, b"", b"")

    data_only_main = (
        '#include "logo.h"\n'
        + CONSUMER_CHECK.format(name="logo_check_data_only")
        + """
int main(void) {
    return logo_check_data_only();
}
"""
    )
    data_command = build_program(
        tmp_path,
        {
            "impl.cpp" if cxx else "impl.c": implementation_unit(),
            "main.cpp" if cxx else "main.c": data_only_main,
        },
        cxx=cxx,
        std="c++11" if cxx else "c99",
        compiler=tool,
    )
    assert run_program(data_command, tmp_path, {"TERM": "xterm-256color"}, terminal=False)[0] == 0


@pytest.mark.toolchain
@pytest.mark.parametrize(
    ("c_tool", "cxx_tool", "impl_cxx", "extra_flags"),
    [
        ("gcc", "g++", False, ()),
        ("gcc", "g++", True, ("-DNDEBUG",)),
        ("clang", "clang++", False, ("-D_GNU_SOURCE",)),
        ("clang", "clang++", True, ("-D_POSIX_C_SOURCE=200809L", "-O2")),
    ],
)
def test_various_units_mixed_c_and_cxx(tmp_path, c_tool, cxx_tool, impl_cxx, extra_flags):
    """Several C and C++ units include logo.h; the implementation lives in either language."""
    eject_module(tmp_path)
    sources = {
        "impl.cpp" if impl_cxx else "impl.c": implementation_unit(),
        "consumer_c.c": SYSTEM_HEADERS_BEFORE
        + '#include "logo.h"\n#include "logo.h"\n'
        + "#include <string.h>\n"
        + CONSUMER_CHECK.format(name="logo_check_from_c"),
        "consumer_cpp.cpp": '#include "logo.h"\n'
        + SYSTEM_HEADERS_BEFORE
        + CONSUMER_CHECK.format(name="logo_check_from_cpp"),
        "main.cpp": SYSTEM_HEADERS_BEFORE
        + '#include "logo.h"\n'
        + 'extern "C" {\nint logo_check_from_c(void);\nint logo_check_from_cpp(void);\n}\n'
        + """
int main(void) {
    if (logo_check_from_c() != 0 || logo_check_from_cpp() != 0) {
        return 1;
    }
    logo_print();
    return 0;
}
""",
    }
    objects = _compile_separately(
        tmp_path,
        sources,
        c_compiler=c_tool,
        cxx_compiler=cxx_tool,
        extra_flags=extra_flags,
    )
    linked = _link(objects, tmp_path, linker=cxx_tool, extra_flags=extra_flags)
    assert linked.returncode == 0, linked.stderr.decode(errors="replace")
    assert linked.stderr == b""

    lines = expected_lines()
    command = [str(tmp_path / ("program.exe" if sys.platform == "win32" else "program"))]
    assert run_program(
        command, tmp_path, {"TERM": "xterm-256color", "COLORTERM": "truecolor"}, terminal=True
    ) == (0, expected_output(lines, "truecolor"), b"")


@pytest.mark.toolchain
@pytest.mark.parametrize("tool", ["gcc", "clang", "g++", "clang++"])
@pytest.mark.parametrize(
    "extra_flags",
    [
        ("-DNDEBUG", "-O2"),
        ("-D_GNU_SOURCE",),
        ("-D_POSIX_C_SOURCE=200809L",),
        ("-DNDEBUG", "-D_GNU_SOURCE", "-D_POSIX_C_SOURCE=200809L", "-O2"),
    ],
)
def test_predefined_macros(tmp_path, tool, extra_flags):
    """NDEBUG, _GNU_SOURCE and _POSIX_C_SOURCE do not break or warn on the header."""
    cxx = tool.endswith("++")
    eject_module(tmp_path)
    source = (
        SYSTEM_HEADERS_BEFORE
        + implementation_unit()
        + """
int main(void) {
    logo_print();
    return 0;
}
"""
    )
    command = build_program(
        tmp_path,
        {f"main.{'cpp' if cxx else 'c'}": source},
        cxx=cxx,
        std="c++17" if cxx else "c11",
        extra_flags=extra_flags,
        compiler=tool,
    )
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    assert run_program(command, tmp_path, env, terminal=True) == (
        0,
        expected_output(expected_lines(), "truecolor"),
        b"",
    )
    assert run_program(command, tmp_path, {}, terminal=False) == (0, b"", b"")
    silent = {**env, "NO_COLOR": "1"}
    assert run_program(command, tmp_path, silent, terminal=True) == (0, b"", b"")


@pytest.mark.toolchain
@pytest.mark.parametrize("tool", ["gcc", "clang", "g++", "clang++"])
def test_missing_implementation_is_a_link_error_naming_logo_print(tmp_path, tool):
    """Including logo.h without LOGO_IMPLEMENTATION compiles cleanly, then fails to link."""
    cxx = tool.endswith("++")
    ext = "cpp" if cxx else "c"
    write_module(tmp_path, expected_lines())
    sources = {
        f"caller1.{ext}": '#include "logo.h"\n\nvoid call_logo(void);\n\nvoid call_logo(void) {\n    logo_print();\n}\n',
        f"caller2.{ext}": '#include "logo.h"\n\nvoid call_logo(void);\n\nint main(void) {\n    call_logo();\n    logo_print();\n    return 0;\n}\n',
    }
    objects = _compile_separately(tmp_path, sources, c_compiler=tool, cxx_compiler=tool)
    linked = _link(objects, tmp_path, linker=tool)
    assert linked.returncode != 0, "linking without LOGO_IMPLEMENTATION must fail"
    assert b"logo_print" in linked.stderr, linked.stderr.decode(errors="replace")


@pytest.mark.toolchain
@pytest.mark.parametrize("tool", ["gcc", "clang"])
def test_serial_console_logo_write_ignores_terminal_and_env(tmp_path, tool):
    """logo_write writes the full logo to a FILE * even with no environment variables,
    with hostile color variables and when stdout is a pipe."""
    eject_module(tmp_path)
    source = (
        implementation_unit()
        + """
int main(int argc, char **argv) {
    int truecolor = argc > 1 && argv[1] != NULL;
    FILE *serial = fopen("serial.log", "wb");
    if (serial == NULL) {
        return 2;
    }
    logo_write(serial, truecolor);
    if (fclose(serial) != 0) {
        return 3;
    }
    logo_write(stdout, truecolor);
    return 0;
}
"""
    )
    command = build_program(
        tmp_path,
        {"serial.c": source},
        std="c99",
        compiler=tool,
    )
    lines = expected_lines()
    expected_256 = expected_output(lines, "256")
    assert run_program(command, tmp_path, {}, terminal=False) == (0, expected_256, b"")
    assert (tmp_path / "serial.log").read_bytes() == expected_256

    hostile = {
        "NO_COLOR": "1",
        "TERM": "dumb",
        "COLORTERM": "truecolor",
        "WT_SESSION": "id",
        "TERM_PROGRAM": "vscode",
    }
    expected_rgb = expected_output(lines, "truecolor")
    assert run_program([*command, "truecolor"], tmp_path, hostile, terminal=True) == (
        0,
        expected_rgb,
        b"",
    )
    assert (tmp_path / "serial.log").read_bytes() == expected_rgb


@pytest.mark.toolchain
@pytest.mark.parametrize("tool", ["gcc", "clang"])
def test_c99_special_sequences_preserve_exact_art(tmp_path, tool):
    """Trigraphs, backslashes, control characters and digits after blocks survive C99."""
    write_module(tmp_path, HARD_LINES)
    source = (
        implementation_unit()
        + """
int main(int argc, char **argv) {
    logo_write(stdout, argc > 1 && argv[1] != NULL);
    return 0;
}
"""
    )
    command = build_program(
        tmp_path, {"hard.c": source}, std="c99", compiler=tool, extra_flags=["-Wtrigraphs"]
    )
    assert run_program(command, tmp_path, {"TERM": "xterm-256color"}, terminal=False) == (
        0,
        expected_output(HARD_LINES, "256"),
        b"",
    )
    assert run_program([*command, "24"], tmp_path, {}, terminal=False) == (
        0,
        expected_output(HARD_LINES, "truecolor"),
        b"",
    )


@pytest.mark.toolchain
def test_without_terminals_only_stdio_is_included(tmp_path):
    module = eject_module(tmp_path)
    missing = tmp_path / "missing"
    missing.mkdir()
    for header in ("unistd.h", "stdlib.h", "string.h"):
        (missing / header).write_text("#error this system does not have it\n")
    main = (
        "#define LOGO_NO_TERMINAL\n#define LOGO_IMPLEMENTATION\n"
        f'#include "{module.name}"\n\n'
        # Any value other than zero asks for 24-bit color.
        "int main(void) {\n    logo_write(stdout, 0);\n    logo_write(stdout, 2);\n"
        "    logo_write(stdout, -1);\n    return 0;\n}\n"
    )
    command = build_program(tmp_path, {"main.c": main}, extra_flags=["-I", str(missing)])
    lines = expected_lines()
    expected = expected_output(lines, "256") + 2 * expected_output(lines, "truecolor")
    assert run_program(command, tmp_path, {}, terminal=False) == (0, expected, b"")
