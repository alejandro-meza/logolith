"""Shared by the tests of the formats that receive the art with its colors resolved."""

import os
import re
import select
import shutil
import subprocess
import threading
import time
from pathlib import Path

import pytest
from typer.testing import CliRunner

from logolith import art, spans
from logolith.cli import app

URL = "https://github.com/alejandro-meza/logolith"
COLORS = ["#ea580c", "#b3497c", "#7c3aed"]
FONT = "smblock"

#: Fonts whose art is hard to write as a literal: backslashes, quotes, dollar and percent
#: signs, braces, Unicode blocks and a non-breaking space.
HARD_FONTS = ["slant", "amc_aaa01", "big_money-ne", "braced", "ansi_shadow", "stronger_than_all"]

#: Text that is special in the literals of some language: escapes, quotes (also the
#: typographic ones, which PowerShell takes as single quotes), C trigraphs, block characters
#: followed by digits, the end of a comment, interpolation and control characters.
HARD_LINES = [
    [spans.Span("\\ \" ' ` \\n $x ${y} $(z) %d {0}  ", (0, 128, 255), 33)],
    [spans.Span("??/ ??( ?\\", (1, 2, 3), 16), spans.Span("\u25881\u2588f\u25887", (4, 5, 6), 17)],
    [spans.Span("\u2018\u2019\u201a\u201b \u201c\u201d\u201e", (7, 8, 9), 232)],
    [spans.Span("*/ /* // # <# #>", (10, 11, 12), 233)],
    [spans.Span("\x01\x7f\u00a0\u200b\u202e\u2028", (13, 14, 15), 234)],
    [],
    [spans.Span("\U0001f600 end\\", (255, 255, 255), 231)],
]

#: Environment of the terminal, and what the logo is printed with: "truecolor", "256" or None.
TERMINALS = [
    ({"TERM": "xterm-256color", "COLORTERM": "truecolor"}, "truecolor"),
    ({"TERM": "xterm-256color", "COLORTERM": "24bit"}, "truecolor"),
    ({"TERM": "xterm-256color"}, "256"),
    ({"TERM": "xterm-256color", "COLORTERM": "other"}, "256"),
    ({"TERM": "xterm-256color", "NO_COLOR": ""}, "256"),
    ({"WT_SESSION": "id"}, "truecolor"),
    ({"TERM_PROGRAM": "vscode"}, "256"),
    ({"TERM": "", "TERM_PROGRAM": "vscode"}, "256"),
    ({"TERM": "xterm-256color", "COLORTERM": "truecolor", "NO_COLOR": "1"}, None),
    ({"TERM": "xterm-256color", "NO_COLOR": "0"}, None),
    ({"TERM": "xterm-256color", "WT_SESSION": "", "COLORTERM": "TRUECOLOR"}, "256"),
    ({"TERM": "DUMB"}, "256"),
    ({"WT_SESSION": "", "TERM_PROGRAM": ""}, None),
    ({"TERM": "dumb"}, None),
    ({"TERM": "dumb", "WT_SESSION": "id"}, None),
    ({"TERM": ""}, None),
    ({}, None),
]


def require_tool(name: str) -> str:
    """The path of a tool. Without it the test is skipped, or fails where it is mandatory."""
    path = shutil.which(name)
    if path is None:
        if os.environ.get("LOGOLITH_REQUIRE_TOOLCHAINS"):
            pytest.fail(f"{name} is not installed")
        pytest.skip(f"{name} is not installed")
    return path


def without_command(source: str) -> str:
    """An exported file without the version and the command, which depend on each run."""
    command = r"^(?:#|//|/\*) Version .*\n.*run in Bash from the project root:\n(?:(?:#|//| \*)   .*\n)+(?: \*/\n)?"
    source = re.sub(command, "", source, count=1, flags=re.M)
    return re.sub(
        r'^  "logolith": .*\n  "install": .*\n  "command": .*\n', "", source, count=1, flags=re.M
    )


def assert_same_export(actual: Path, example: Path) -> None:
    """Byte for byte, except for the version and the command."""
    contents = [without_command(path.read_bytes().decode()) for path in (actual, example)]
    assert contents[0] == contents[1]


def type_roots(tsc: str) -> str:
    """Where the types of Node are installed: next to the compiler."""
    beside = Path(tsc).parent / "node_modules" / "@types"  # npm on Windows
    return str(beside if beside.is_dir() else Path(tsc).resolve().parents[2] / "@types")


def eject(output_format: str, output: Path, *extra: str, font: str = FONT, mode: str = "diagonal"):
    """Run `eject` with the art and the guide next to `output`."""
    args = ["eject", "demo", "--format", output_format, "--colors", ",".join(COLORS)]
    args += ["--font", font, "--mode", mode, "-o", str(output)]
    args += ["--resource-out", str(output.parent / "logo.txt")]
    args += ["--readme-out", str(output.parent / "README.md")]
    return CliRunner().invoke(app, [*args, *extra])


def expected_lines(font: str = FONT, mode: str = "diagonal", seed: int = 0):
    """The spans that the exported file must contain."""
    return spans.split(art.render("demo", font), COLORS, mode, seed)


def expected_output(lines, depth: str | None) -> bytes:
    """What the exported function must write to the terminal."""
    if depth is None:
        return b""
    output = ""
    for line in lines:
        for span in line:
            color = "2;{};{};{}".format(*span.rgb) if depth == "truecolor" else f"5;{span.ansi256}"
            output += f"\033[1;38;{color}m{span.text}"
        output += "\033[0m\n"
    return output.encode()


def run_program(command: list[str], cwd: Path, env: dict[str, str], *, terminal: bool = True):
    """Exit code, standard output and standard error, on a pseudo-terminal or on a pipe.

    The program only sees `env`, plus a PATH.
    """
    environment = {"PATH": os.environ["PATH"], **env}
    if not terminal:
        result = subprocess.run(command, cwd=cwd, env=environment, capture_output=True, timeout=60)
        return result.returncode, result.stdout, result.stderr
    import pty  # Unix only

    master, slave = pty.openpty()
    try:
        process = subprocess.Popen(
            command,
            cwd=cwd,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=slave,
            stderr=subprocess.PIPE,
        )
        errors = []
        reader = threading.Thread(target=lambda: errors.append(process.stderr.read()), daemon=True)
        reader.start()
        output, deadline = b"", time.monotonic() + 60
        # The slave stays open while reading: macOS drops pending data on close.
        while True:
            finished = process.poll() is not None
            if select.select([master], [], [], 0.05)[0]:
                output += os.read(master, 65536)
            elif finished:
                break
            if time.monotonic() > deadline:
                process.kill()
                process.wait()
                pytest.fail(f"{command} did not finish")
        reader.join()
        process.stderr.close()
    finally:
        os.close(slave)
        os.close(master)
    return process.returncode, output.replace(b"\r\n", b"\n"), errors[0]
