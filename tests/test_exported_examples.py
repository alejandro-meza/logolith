"""Build and run the versioned examples, also on Windows and with the oldest supported tools."""

import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
from native_export import expected_lines, expected_output, require_tool, run_program, type_roots

from logolith import spans

EXAMPLES = Path(__file__).parent / "fixtures" / "eject"
EXECUTABLE = "logo-example.exe" if sys.platform == "win32" else "logo-example"
#: Node does not start on Windows without it.
SYSTEM = {name: os.environ[name] for name in ("SYSTEMROOT",) if name in os.environ}

#: Prints the logo, or its width when there is an argument.
NODE_MAIN = """import process from "node:process";
import {{ printLogo, width }} from "./{module}";

if (process.argv.length > 2) process.stdout.write(String(width));
else printLogo();
"""


def build(command: list[str], cwd: Path) -> None:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stdout + result.stderr


def build_rust(directory: Path) -> list[str]:
    compiler = require_tool("rustc")
    (directory / "logo").mkdir()
    shutil.copy(EXAMPLES / "rust_diagonal" / "mod.rs", directory / "logo")
    (directory / "main.rs").write_text(
        "mod logo;\n\nfn main() {\n    if std::env::args().len() > 1 {\n"
        '        print!("{}", logo::WIDTH);\n'
        "    } else {\n        logo::print_logo();\n    }\n}\n"
    )
    build([compiler, "--edition", "2021", "-D", "warnings", "main.rs", "-o", EXECUTABLE], directory)
    return [str(directory / EXECUTABLE)]


def build_javascript(directory: Path) -> list[str]:
    node = require_tool("node")
    shutil.copy(EXAMPLES / "javascript_diagonal" / "index.js", directory / "index.mjs")
    (directory / "main.mjs").write_text(NODE_MAIN.format(module="index.mjs"))
    return [node, "main.mjs"]


def build_typescript(directory: Path) -> list[str]:
    node, tsc = require_tool("node"), require_tool("tsc")
    shutil.copy(EXAMPLES / "typescript_diagonal" / "index.ts", directory)
    (directory / "package.json").write_text('{"type": "module"}\n')
    (directory / "main.ts").write_text(NODE_MAIN.format(module="index.js"))
    options = ["--strict", "--module", "nodenext", "--target", "es2022", "--rootDir", "."]
    options += ["--typeRoots", type_roots(tsc), "--types", "node", "--outDir", "."]
    build([tsc, *options, "main.ts"], directory)
    return [node, "main.js"]


def build_go(directory: Path) -> list[str]:
    go = require_tool("go")
    (directory / "logo").mkdir()
    shutil.copy(EXAMPLES / "go_diagonal" / "logo.go", directory / "logo")
    (directory / "go.mod").write_text("module example\n\ngo 1.21\n")
    (directory / "main.go").write_text(
        'package main\n\nimport (\n\t"example/logo"\n\t"fmt"\n\t"os"\n)\n\n'
        "func main() {\n\tif len(os.Args) > 1 {\n\t\tfmt.Print(logo.Width)\n"
        "\t} else {\n\t\tlogo.Print()\n\t}\n}\n"
    )
    build([go, "build", "-o", EXECUTABLE, "."], directory)
    return [str(directory / EXECUTABLE)]


@pytest.fixture(scope="module", params=[build_rust, build_javascript, build_typescript, build_go])
def example(request, tmp_path_factory):
    directory = tmp_path_factory.mktemp("example")
    return request.param(directory), directory


@pytest.mark.toolchain
def test_example_knows_its_width(example):
    command, directory = example
    actual = run_program([*command, "width"], directory, SYSTEM, terminal=False)
    assert actual == (0, str(spans.width(expected_lines())).encode(), b"")


@pytest.mark.toolchain
def test_example_stays_silent_when_redirected(example):
    command, directory = example
    env = {**SYSTEM, "TERM": "xterm-256color", "WT_SESSION": "id"}
    assert run_program(command, directory, env, terminal=False) == (0, b"", b"")


@pytest.mark.toolchain
@pytest.mark.skipif(sys.platform == "win32", reason="Windows consoles rewrite the output")
@pytest.mark.parametrize(
    ("env", "depth"),
    [
        ({"TERM": "xterm-256color", "COLORTERM": "truecolor"}, "truecolor"),
        ({"TERM": "xterm-256color"}, "256"),
        ({}, None),
    ],
)
def test_example_prints_the_logo(example, env, depth):
    command, directory = example
    expected = expected_output(expected_lines(), depth)
    assert run_program(command, directory, env) == (0, expected, b"")


def run_on_windows_console(command: list[str], cwd: Path, env: dict[str, str]) -> str:
    """What a real Windows console sends to the window that shows it."""
    import winpty

    block = "".join(f"{name}={value}\0" for name, value in env.items())
    console = winpty.PTY(120, 30)
    arguments = " " + subprocess.list2cmdline(command[1:])
    assert console.spawn(command[0], cmdline=arguments, cwd=str(cwd), env=block)
    output, deadline, quiet = "", time.monotonic() + 30, 0
    # The console can deliver its last output shortly after the program ends.
    while quiet < 20:
        assert time.monotonic() < deadline, f"{command} did not finish"
        try:
            chunk = console.read(blocking=False)
        except winpty.WinptyError:
            assert not console.isalive()
            break
        output += chunk
        quiet = 0 if chunk or console.isalive() else quiet + 1
        time.sleep(0.05)
    assert console.get_exitstatus() == 0
    return output


def colored_characters(output: str) -> list[tuple[str, str | None]]:
    """Every visible character with the color in effect, as "2;r;g;b" or "5;n"."""
    characters, color = [], None
    # Window titles, then styles, then cursor movements and other modes, then text.
    pattern = r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[([0-9;]*)m|\x1b\[[0-9;?]*[ -/]*[@-~]|(\S)"
    for match in re.finditer(pattern, output):
        style, char = match.groups()
        if char:
            characters.append((char, color))
        elif style is not None:
            found = re.search(r"(?:^|;)38;(2;\d+;\d+;\d+|5;\d+)", style)
            color = found.group(1) if found else (None if style in ("", "0") else color)
    return characters


@pytest.mark.parametrize("depth", ["truecolor", "256"])
def test_colored_characters_reads_the_expected_output(depth):
    assert colored_characters(expected_output(expected_lines(), depth).decode()) == visible(depth)


def visible(depth: str | None) -> list[tuple[str, str | None]]:
    if depth is None:
        return []
    return [
        (char, "2;{};{};{}".format(*span.rgb) if depth == "truecolor" else f"5;{span.ansi256}")
        for line in expected_lines()
        for span in line
        for char in span.text
        if not char.isspace()
    ]


@pytest.mark.toolchain
@pytest.mark.skipif(sys.platform != "win32", reason="needs a Windows console")
@pytest.mark.parametrize(
    ("env", "depth"),
    [({"WT_SESSION": "id"}, "truecolor"), ({"TERM_PROGRAM": "vscode"}, "256"), ({}, None)],
)
def test_example_on_a_windows_console(example, env, depth):
    command, directory = example
    output = run_on_windows_console(command, directory, {**SYSTEM, **env})
    assert colored_characters(output) == visible(depth), repr(output)
