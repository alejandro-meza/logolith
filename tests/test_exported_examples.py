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
#: What decides whether the logo is printed, and how.
TERMINAL = ("TERM", "NO_COLOR", "COLORTERM", "WT_SESSION", "TERM_PROGRAM")
#: On Windows, programs run with everything else that a real session has: PowerShell uses it
#: to find its modules.
SYSTEM = {name: value for name, value in os.environ.items() if name not in TERMINAL}
if sys.platform != "win32":
    SYSTEM = {}
#: What .NET and PowerShell write to a terminal around the output of a program.
RUNTIME_SEQUENCES = rb"\x1b\[\?1h\x1b=|\x1b\[39;49m"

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


C_MAIN = """#include "logo.h"

int main(int argc, char **argv) {
    (void)argv;
    if (argc > 1) {
        printf("%d", LOGO_WIDTH);
    } else {
        logo_print();
    }
    return 0;
}
"""


def build_with_c_compiler(directory: Path, name: str, unix: list[str], windows: list[str]):
    shutil.copy(EXAMPLES / "c_diagonal" / "logo.h", directory)
    (directory / name).write_text(C_MAIN)
    # The implementation goes in another file, always as C: extern "C" has to link.
    (directory / "logo.c").write_text('#define LOGO_IMPLEMENTATION\n#include "logo.h"\n')
    if sys.platform == "win32":
        command = [require_tool("cl"), "/nologo", "/W4", "/WX", *windows, name, "logo.c"]
        command.append(f"/Fe:{EXECUTABLE}")
    else:
        warnings = ["-Wall", "-Wextra", "-Wpedantic", "-Werror"]
        build([require_tool("gcc"), "-std=c99", *warnings, "-c", "logo.c"], directory)
        command = [require_tool(unix[0]), *unix[1:], *warnings, name, "logo.o", "-o", EXECUTABLE]
    build(command, directory)
    return [str(directory / EXECUTABLE)]


def build_c(directory: Path) -> list[str]:
    return build_with_c_compiler(directory, "main.c", ["gcc", "-std=c99"], ["/std:c11"])


def build_cpp(directory: Path) -> list[str]:
    windows = ["/EHsc", "/permissive-"]
    return build_with_c_compiler(directory, "main.cpp", ["g++", "-std=c++11"], windows)


def build_csharp(directory: Path) -> list[str]:
    dotnet = require_tool("dotnet")
    version = subprocess.run([dotnet, "--version"], cwd=directory, capture_output=True, text=True)
    framework = f"net{version.stdout.split('.')[0]}.0"
    shutil.copy(EXAMPLES / "csharp_diagonal" / "Logo.cs", directory)
    (directory / "Program.cs").write_text(
        "if (args.Length > 0) System.Console.Write(Logo.Width);\nelse Logo.Print();\n"
    )
    (directory / "example.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType>'
        f"<TargetFramework>{framework}</TargetFramework><Nullable>enable</Nullable>"
        "<TreatWarningsAsErrors>true</TreatWarningsAsErrors></PropertyGroup></Project>\n"
    )
    build([dotnet, "build", "--nologo", "-o", "out"], directory)
    return [dotnet, str(directory / "out" / "example.dll")]


def build_powershell(directory: Path, program: str = "pwsh") -> list[str]:
    shell = require_tool(program)
    shutil.copy(EXAMPLES / "powershell_diagonal" / "logo.ps1", directory)
    (directory / "main.ps1").write_text(
        "Set-StrictMode -Version Latest\n$ErrorActionPreference = 'Stop'\n"
        '. "$PSScriptRoot/logo.ps1"\n'
        "if ($args.Count) { [Console]::Out.Write((Get-Logo).Width) } else { Show-Logo }\n"
    )
    policy = ["-ExecutionPolicy", "Bypass"] if sys.platform == "win32" else []
    return [shell, "-NoProfile", *policy, "-File", str(directory / "main.ps1")]


def build_windows_powershell(directory: Path) -> list[str]:
    if sys.platform != "win32":
        pytest.skip("Windows PowerShell 5.1 only exists on Windows")
    return build_powershell(directory, "powershell")


BUILDERS = [
    build_rust,
    build_javascript,
    build_typescript,
    build_go,
    build_c,
    build_cpp,
    build_csharp,
    build_powershell,
    build_windows_powershell,
]


@pytest.fixture(scope="module", params=BUILDERS, ids=lambda build: build.__name__[6:])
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
    code, output, errors = run_program(command, directory, env)
    output = re.sub(RUNTIME_SEQUENCES, b"", output)
    assert (code, output, errors) == (0, expected_output(expected_lines(), depth), b"")


def run_on_windows_console(command: list[str], cwd: Path, env: dict[str, str]) -> str:
    """What a real Windows console sends to the window that shows it."""
    import winpty

    block = "".join(f"{name}={value}\0" for name, value in env.items())
    console = winpty.PTY(120, 30)
    arguments = " " + subprocess.list2cmdline(command[1:])
    assert console.spawn(command[0], cmdline=arguments, cwd=str(cwd), env=block)
    # The first start of Windows PowerShell can take more than half a minute on a CI machine.
    output, deadline, quiet = "", time.monotonic() + 180, 0
    # The console can deliver its last output shortly after the program ends.
    while quiet < 20:
        assert time.monotonic() < deadline, f"{command} did not finish: {output!r}"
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


#: Row and column of a cell from the first one of the logo, its character, color and boldness.
Cell = tuple[int, int, str, str | None, bool]


def visible_cells(output: str) -> list[Cell]:
    """The cells that end up drawn on a terminal, read as a terminal would.

    A Windows console does not forward what the program wrote: it draws the result again, with
    its own movements instead of some spaces.
    """
    cells: dict[tuple[int, int], tuple[str, str | None, bool]] = {}
    row = column = 0
    color, bold = None, False
    pattern = (
        r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"  # window titles
        r"|\x1b\[(?P<args>[0-9;?]*)[ -/]*(?P<final>[@-~])|\x1b[=>78]|(?P<char>.)"
    )
    for match in re.finditer(pattern, output, re.DOTALL):
        args, final, char = match["args"], match["final"], match["char"]
        number = int(args) if args and args.isdigit() else 1
        if char == "\r":
            column = 0
        elif char == "\n":
            row += 1
        elif char and char.isprintable():
            if char != " ":
                cells[row, column] = (char, color, bold)
            column += 1
        elif final == "C":
            column += number
        elif final == "H":
            place = [int(part or 1) - 1 for part in (args or "1;1").split(";")]
            row, column = place[0], place[1] if len(place) > 1 else 0
        elif final == "m":
            if args in ("", "0") or args.startswith("0;"):
                color, bold = None, False
            if re.search(r"(?:^|;)22(?:;|$)", args):
                bold = False
            if re.match(r"(?:0;)?1(?:;|$)", args):
                bold = True
            found = re.search(r"(?:^|;)38;(2;\d+;\d+;\d+|5;\d+)", args)
            color = found[1] if found else None if args in ("39", "0", "") else color
    drawn = sorted(cells.items())
    return [(row, column, *cell) for (row, column), cell in drawn]


def expected_cells(depth: str | None) -> list[Cell]:
    output = expected_output(expected_lines(), depth).decode()
    return visible_cells(output.replace("\n", "\r\n"))


def test_visible_cells_reads_position_color_and_boldness():
    drawn = "\x1b[1;38;5;16ma \x1b[38;2;1;2;3mb\x1b[0m\r\nc"
    cells = [(0, 0, "a", "5;16", True), (0, 2, "b", "2;1;2;3", True), (1, 0, "c", None, False)]
    assert visible_cells(drawn) == cells
    assert visible_cells("\x1b[2;1Hc\x1b[H\x1b[1;38;5;16ma\x1b[C\x1b[38;2;1;2;3mb") == cells
    assert expected_cells(None) == []
    assert {cell[4] for cell in expected_cells("256")} == {True}


@pytest.mark.toolchain
@pytest.mark.skipif(sys.platform != "win32", reason="needs a Windows console")
@pytest.mark.parametrize(
    ("env", "depth"),
    [({"WT_SESSION": "id"}, "truecolor"), ({"TERM_PROGRAM": "vscode"}, "256"), ({}, None)],
)
def test_example_on_a_windows_console(example, env, depth):
    command, directory = example
    output = run_on_windows_console(command, directory, {**SYSTEM, **env})
    assert visible_cells(output) == expected_cells(depth), repr(output)


@pytest.mark.toolchain
@pytest.mark.skipif(sys.platform != "win32", reason="needs a Windows console")
@pytest.mark.parametrize("page", ["437", "850"])
def test_example_ignores_the_code_page_and_leaves_it_alone(example, page):
    command, directory = example
    script = directory / "legacy.cmd"
    script.write_text(
        f"@chcp {page} >nul\n@{subprocess.list2cmdline(command)}\n@echo #\n@chcp\n", newline="\r\n"
    )
    shell = [require_tool("cmd"), "/d", "/c", str(script)]
    output = run_on_windows_console(shell, directory, {**SYSTEM, "WT_SESSION": "id"})
    logo = expected_cells("truecolor")
    cells = visible_cells(output)
    assert cells[: len(logo)] == logo, repr(output)
    rest = "".join(cell[2] for cell in cells[len(logo) :])
    assert rest.startswith("#") and rest.endswith(page), repr(output)
