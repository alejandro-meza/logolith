"""Shared helpers to write and compile C/C++ programs against an exported `logo.h`.

Callers mark their tests with `@pytest.mark.toolchain`. Each helper builds a binary once
and returns the command list to run it many times with `native_export.run_program`.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from native_export import COLORS, FONT, eject, require_tool

from logolith import c_scaffold
from logolith.spans import Span

#: Warning flags that every generated program must pass without any diagnostic.
STRICT_FLAGS = ("-Wall", "-Wextra", "-Wpedantic", "-Wshadow", "-Wconversion", "-Werror")


def write_module(
    directory: Path,
    lines: list[list[Span]],
    *,
    mode: str = "diagonal",
    colors: Sequence[str] = COLORS,
    name: str = "logo.h",
) -> Path:
    """Write `c_scaffold.build_module(lines)` to `directory / name` and return its path."""
    path = directory / name
    source = c_scaffold.build_module(lines, mode=mode, colors=list(colors))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(source.encode("ascii"))
    return path


def eject_module(
    directory: Path,
    *,
    font: str = FONT,
    mode: str = "diagonal",
    name: str = "logo.h",
) -> Path:
    """Run `eject --format c` writing into `directory` and return the exported header path."""
    path = directory / name
    result = eject("c", path, font=font, mode=mode)
    assert result.exit_code == 0, result.output
    return path


def implementation_unit(header: str = "logo.h") -> str:
    """Source of a translation unit that compiles the implementation of `header`."""
    return f'#define LOGO_IMPLEMENTATION\n#include "{header}"\n'


def build_program(
    directory: Path,
    sources: Mapping[str, str],
    *,
    cxx: bool = False,
    std: str | None = None,
    extra_flags: Sequence[str] = (),
    compiler: str | None = None,
    name: str = "program",
) -> list[str]:
    """Write `sources` (relative path -> code) in `directory`, compile them into one binary
    with strict warnings as errors, and return its command list (with no arguments).

    Defaults to C99 (`cc`) or C++11 (`c++` with `cxx=True`). Pass `compiler` (for example
    `gcc`, `g++`, `clang`, `clang++`) or `extra_flags` (`-D...`) to override the defaults.
    """
    tool = require_tool(compiler or ("c++" if cxx else "cc"))
    standard = std or ("c++11" if cxx else "c99")
    for relative, code in sources.items():
        path = directory / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(code.encode("utf-8"))
    binary = name + (".exe" if sys.platform == "win32" else "")
    command = [
        tool,
        f"-std={standard}",
        "-x",
        "c++" if cxx else "c",
        *STRICT_FLAGS,
        *extra_flags,
        "-I",
        str(directory),
        *sources,
        "-o",
        binary,
    ]
    result = subprocess.run(command, cwd=directory, capture_output=True, text=True, timeout=180)
    assert result.returncode == 0, f"{command}\n{result.stdout}{result.stderr}"
    assert result.stderr == "", result.stderr
    return [str(directory / binary)]
