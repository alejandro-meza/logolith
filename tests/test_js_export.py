"""The JavaScript and TypeScript logo modules written by `eject`."""

import json
import os
import pty
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from native_export import (
    COLORS,
    HARD_FONTS,
    TERMINALS,
    URL,
    assert_same_export,
    eject,
    expected_lines,
    expected_output,
    require_tool,
    run_program,
    type_roots,
)

from logolith import colorize, js_scaffold
from logolith.spans import Span

FORMATS = ["javascript", "typescript"]
FIXTURES = Path(__file__).parent / "fixtures" / "eject"
STRICT_TS_FLAGS = [
    "--noUnusedLocals",
    "--module",
    "nodenext",
    "--target",
    "es2022",
    "--verbatimModuleSyntax",
    "--isolatedModules",
    "--erasableSyntaxOnly",
]


def extension(output_format: str) -> str:
    return "ts" if output_format == "typescript" else "js"


def module_rel(output_format: str) -> Path:
    return Path("src") / "logo" / f"index.{extension(output_format)}"


def run_tsc(tsc: str, cwd: Path, files: list[Path], *flags: str) -> None:
    command = [
        tsc,
        *[str(path) for path in files],
        "--strict",
        "--typeRoots",
        type_roots(tsc),
        "--types",
        "node",
        *flags,
    ]
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert result.stdout == "" and result.stderr == "", (result.stdout, result.stderr)


def write_esm_package(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "package.json").write_text('{"type": "module"}\n', encoding="utf-8")


def compile_sources(project: Path, output_format: str, files: list[Path]) -> Path:
    """Compile `src/...` into `build/...` (or return `src` for plain JavaScript)."""
    tsc = require_tool("tsc")
    if output_format == "javascript":
        run_tsc(
            tsc,
            project,
            files,
            "--checkJs",
            "--noUnusedLocals",
            "--module",
            "nodenext",
            "--target",
            "es2022",
            "--noEmit",
        )
        return project / "src"

    build = project / "build"
    run_tsc(
        tsc,
        project,
        files,
        "--rootDir",
        str(project / "src"),
        "--outDir",
        str(build),
        *STRICT_TS_FLAGS,
    )
    shutil.copy(project / "package.json", build / "package.json")
    return build


def as_dicts(lines: list[list[Span]]) -> list[list[dict]]:
    return [
        [{"text": span.text, "rgb": list(span.rgb), "ansi256": span.ansi256} for span in line]
        for line in lines
    ]


def test_module_and_guide_shape():
    sample = [[Span('a"b\\c` ${x}\u2028\x00', (1, 2, 3), 4)]]
    for ts in (False, True):
        source = js_scaffold.build_module(sample, mode="noise", colors=COLORS, typescript=ts)
        assert source.splitlines()[0] == f"// Generated with logolith: {URL}"
        assert 'import process from "node:process";' in source
        assert "require(" not in source and "\r" not in source
        assert source.endswith("\n") and not source.endswith("\n\n")
        assert "// prettier-ignore\nexport const lines" in source
        assert "\\u2028" in source and "\\u0000" in source and '\\"' in source and "\\\\" in source
        for raw in ("\u2028", "\x00"):
            assert raw not in source
        if ts:
            assert "export interface Span {" in source
            assert "readonly text: string;" in source
            assert "readonly rgb: readonly [number, number, number];" in source
            assert "export const lines: readonly (readonly Span[])[]" in source
            assert "export function printLogo(): void {" in source
        else:
            assert "@typedef" in source and "} Span */" in source
            assert "export const lines = [" in source
            assert "export function printLogo() {" in source

        guide = js_scaffold.build_readme(typescript=ts)
        assert f"Generated with [logolith]({URL})" in guide
        target = "src/logo/index.ts" if ts else "src/logo/index.js"
        assert f"`{target}`" in guide
        assert "`logo.txt`" in guide and "export it again" in guide
        assert "Node.js 20" in guide and "printLogo()" in guide and "lines" in guide
        for variable in ("NO_COLOR", "TERM", "COLORTERM", "WT_SESSION", "TERM_PROGRAM"):
            assert f"`{variable}`" in guide
        assert "Windows" in guide


@pytest.mark.toolchain
@pytest.mark.parametrize("output_format", FORMATS)
def test_art_and_colors_survive_five_modes_and_hard_fonts(tmp_path, output_format):
    node = require_tool("node")
    ts = output_format == "typescript"
    ext = extension(output_format)
    project = tmp_path / output_format
    module_dir = project / "src" / "logo"
    module_dir.mkdir(parents=True)
    write_esm_package(project)

    cases: list[tuple[str, list[list[Span]]]] = [
        (f"mode_{mode}", expected_lines(mode=mode)) for mode in colorize.MODES
    ]
    cases += [
        (f"font_{re.sub(r'[^A-Za-z0-9_]', '_', font)}", expected_lines(font=font))
        for font in HARD_FONTS
    ]
    nasty = [
        [
            Span("\\ \" ' ` ${a} \\n  ", (0, 128, 255), 21),
            Span("\x00\x07\x1b\x7f\x85\x9b\r\n\t", (1, 2, 3), 1),
            Span("\U000e0020\U0001fffe", (4, 5, 6), 2),
        ],
        [
            Span("\u2028\u2029\u00a0\u200b\u202e\u00ad", (9, 8, 7), 15),
            Span("█▄▀▌▐ ▀😀e\u0301   ", (255, 0, 1), 196),
        ],
        [],
    ]
    cases.append(("nasty_literals", nasty))

    files = []
    for name, data in cases:
        module_path = module_dir / f"{name}.{ext}"
        module_path.write_text(
            js_scaffold.build_module(data, mode="diagonal", colors=COLORS, typescript=ts),
            encoding="utf-8",
        )
        driver = project / "src" / f"driver_{name}.{ext}"
        driver.write_text(
            'import process from "node:process";\n'
            f'import {{ lines, printLogo }} from "./logo/{name}.js";\n'
            'if (process.argv[2] === "dump") process.stdout.write(JSON.stringify(lines));\n'
            "else printLogo();\n",
            encoding="utf-8",
        )
        files += [module_path, driver]

    if ts:
        consumer = project / "src" / "consumer.ts"
        consumer.write_text(
            'import type { Span } from "./logo/mode_zones.js";\n'
            'import { lines } from "./logo/mode_zones.js";\n'
            "const first: Span = lines[0][0];\n"
            "process.stdout.write(first.text);\n",
            encoding="utf-8",
        )
        files.append(consumer)

    build = compile_sources(project, output_format, files)

    for name, data in cases:
        compiled = build / f"driver_{name}.js"
        code, output, errors = run_program(
            [node, str(compiled), "dump"], project, {}, terminal=False
        )
        assert (code, errors) == (0, b""), (name, errors)
        assert json.loads(output) == as_dicts(data), name

        code, output, errors = run_program(
            [node, str(compiled)],
            project,
            {"TERM": "xterm-256color", "COLORTERM": "truecolor"},
            terminal=True,
        )
        assert (code, errors) == (0, b""), (name, errors)
        assert output == expected_output(data, "truecolor"), name


@pytest.mark.toolchain
@pytest.mark.parametrize("output_format", FORMATS)
def test_terminal_matrix_and_redirected_output(tmp_path, output_format):
    node = require_tool("node")
    ext = extension(output_format)
    project = tmp_path
    rel = module_rel(output_format)
    result = eject(output_format, project / rel)
    assert result.exit_code == 0, result.output
    write_esm_package(project)

    driver = project / "src" / "main" / f"cli.{ext}"
    driver.parent.mkdir(parents=True, exist_ok=True)
    driver.write_text(
        'import { printLogo } from "../logo/index.js";\nprintLogo();\n', encoding="utf-8"
    )
    if output_format == "typescript":
        build = project / "build"
        run_tsc(
            require_tool("tsc"),
            project,
            [project / rel, driver],
            "--rootDir",
            str(project / "src"),
            "--outDir",
            str(build),
            *STRICT_TS_FLAGS,
        )
        shutil.copy(project / "package.json", build / "package.json")
        command = [node, str(build / "main" / "cli.js")]
    else:
        command = [node, str(driver)]

    # Nothing in the module reads logo.txt: remove it and run the whole matrix.
    (project / "src" / "logo" / "logo.txt").unlink()
    expected = expected_lines()
    for env, depth in TERMINALS:
        code, out, errors = run_program(command, project, env, terminal=True)
        assert (code, errors) == (0, b""), env
        assert out == expected_output(expected, depth), env

        code, out, errors = run_program(command, project, env, terminal=False)
        assert (code, out, errors) == (0, b"", b""), env


@pytest.mark.toolchain
@pytest.mark.parametrize("output_format", FORMATS)
def test_import_alone_prints_nothing(tmp_path, output_format):
    node = require_tool("node")
    ext = extension(output_format)
    project = tmp_path
    write_esm_package(project)
    data = expected_lines(font="stronger_than_all")
    module = project / "src" / "logo" / f"index.{ext}"
    module.parent.mkdir(parents=True)
    module.write_text(
        js_scaffold.build_module(
            data, mode="diagonal", colors=COLORS, typescript=output_format == "typescript"
        ),
        encoding="utf-8",
    )
    importer = project / "src" / f"importer.{ext}"
    importer.write_text(
        'import process from "node:process";\n'
        'import { lines } from "./logo/index.js";\n'
        "process.stdout.write(String(lines.length));\n",
        encoding="utf-8",
    )
    build = compile_sources(project, output_format, [module, importer])
    code, out, errors = run_program(
        [node, str(build / "importer.js")], project, TERMINALS[0][0], terminal=True
    )
    assert (code, errors) == (0, b"")
    assert out == str(len(data)).encode()


@pytest.mark.toolchain
@pytest.mark.parametrize("output_format", FORMATS)
def test_guide_examples_work_as_written(tmp_path, output_format):
    node = require_tool("node")
    ext = extension(output_format)
    project = tmp_path / "project"
    rel = module_rel(output_format)
    result = eject(output_format, project / rel)
    assert result.exit_code == 0, result.output
    write_esm_package(project)

    guide = (project / "src" / "logo" / "README.md").read_text(encoding="utf-8")
    fence = "ts" if output_format == "typescript" else "js"
    blocks = re.findall(rf"```{fence}\n(.*?)```", guide, re.DOTALL)
    assert len(blocks) == 2

    expected = expected_lines()
    truecolor_env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    for index, block in enumerate(blocks):
        app = project / f"cli_{index}.{ext}"
        app.write_text(block, encoding="utf-8")
        if output_format == "typescript":
            out_dir = project / f"out_{index}"
            run_tsc(
                require_tool("tsc"),
                project,
                [project / rel, app],
                "--rootDir",
                str(project),
                "--outDir",
                str(out_dir),
                *STRICT_TS_FLAGS,
            )
            shutil.copy(project / "package.json", out_dir / "package.json")
            command = [node, str(out_dir / f"cli_{index}.js")]
        else:
            run_tsc(
                require_tool("tsc"),
                project,
                [project / rel, app],
                "--checkJs",
                "--noUnusedLocals",
                "--module",
                "nodenext",
                "--target",
                "es2022",
                "--noEmit",
            )
            command = [node, str(app)]
        assert run_program(command, project, truecolor_env, terminal=True) == (
            0,
            expected_output(expected, "truecolor"),
            b"",
        )


@pytest.mark.toolchain
@pytest.mark.parametrize("output_format", FORMATS)
def test_consumers_pass_strict_without_warnings(tmp_path, output_format):
    tsc = require_tool("tsc")
    ext = extension(output_format)
    project = tmp_path / output_format
    write_esm_package(project)
    target = project / "src" / "logo" / f"index.{ext}"
    target.parent.mkdir(parents=True)
    target.write_text(
        js_scaffold.build_module(
            expected_lines(mode="noise"),
            mode="noise",
            colors=COLORS,
            typescript=output_format == "typescript",
        ),
        encoding="utf-8",
    )

    import_path = "./src/logo/index.js"
    consumers = {
        "data_only": (
            f'import {{ lines }} from "{import_path}";\n'
            "process.stdout.write(String(lines.length));\n"
        ),
        "print_only": f'import {{ printLogo }} from "{import_path}";\nprintLogo();\n',
        "both": (
            f'import {{ lines, printLogo }} from "{import_path}";\n'
            "if (lines.length > 0) printLogo();\n"
        ),
    }
    paths = []
    for name, code in consumers.items():
        consumer = project / f"{name}.{ext}"
        consumer.write_text(code, encoding="utf-8")
        paths.append(consumer)

    if output_format == "typescript":
        for extra in (
            ("--noEmit",),
            ("--noEmit", "--noUnusedLocals", "--module", "nodenext", "--target", "es2022"),
            ("--noEmit", *STRICT_TS_FLAGS),
        ):
            run_tsc(tsc, project, [target, *paths], *extra)
    else:
        for extra in (
            ("--noEmit", "--checkJs"),
            ("--noEmit", "--checkJs", "--noUnusedLocals"),
            (
                "--noEmit",
                "--checkJs",
                "--noUnusedLocals",
                "--module",
                "nodenext",
                "--target",
                "es2022",
            ),
        ):
            run_tsc(tsc, project, [target, *paths], *extra)


@pytest.mark.parametrize("output_format", FORMATS)
def test_fixtures_match_byte_for_byte(tmp_path, output_format):
    name = f"{output_format}_diagonal"
    ext = extension(output_format)
    logo = tmp_path / name
    result = eject(output_format, logo / f"index.{ext}")
    assert result.exit_code == 0, result.output
    expected_dir = FIXTURES / name
    assert_same_export(logo / f"index.{ext}", expected_dir / f"index.{ext}")
    assert (logo / "README.md").read_bytes() == (expected_dir / "README.md").read_bytes()


@pytest.mark.toolchain
def test_terminal_closed_before_printing_does_not_stop_the_program(tmp_path):
    node = require_tool("node")
    assert eject("javascript", tmp_path / "index.mjs").exit_code == 0
    # Node decides whether stdout is a terminal only once, before the terminal goes away.
    (tmp_path / "main.mjs").write_text(
        'import { printLogo } from "./index.mjs";\n'
        "process.stderr.write(String(process.stdout.isTTY));\n"
        'process.stdin.once("data", () => {\n'
        "  printLogo();\n"
        '  setTimeout(() => process.stderr.write(" done"), 50);\n'
        "  process.stdin.pause();\n"
        "});\n"
    )
    master, slave = pty.openpty()
    process = subprocess.Popen(
        [node, "main.mjs"],
        cwd=tmp_path,
        env={"PATH": os.environ["PATH"], "TERM": "xterm-256color"},
        stdin=subprocess.PIPE,
        stdout=slave,
        stderr=subprocess.PIPE,
    )
    os.close(slave)
    assert process.stderr.read(4) == b"true"
    os.close(master)
    _, errors = process.communicate(b"go\n", timeout=20)
    assert (process.returncode, errors) == (0, b" done")
