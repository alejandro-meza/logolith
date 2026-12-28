"""The Rust module written by `eject --format rust`."""

import os
import pty
import re
import subprocess
from pathlib import Path

import pytest
from native_export import (
    FONT,
    HARD_FONTS,
    TERMINALS,
    URL,
    assert_same_export,
    eject,
    expected_lines,
    expected_output,
    require_tool,
    run_program,
)

from logolith import art, colorize, rust_scaffold, spans
from logolith.scaffold import PROJECT_URL

FIXTURE = Path(__file__).parent / "fixtures" / "eject" / "rust_diagonal"

PRINT_ONLY_MAIN = """mod logo;

fn main() {
    logo::print_logo();
}
"""

CONTINUE_MAIN = """mod logo;

fn main() {
    logo::print_logo();
    eprintln!("after logo");
}
"""

DATA_ONLY_MAIN = """mod logo;

fn main() {
    let mut weight: usize = 0;
    for line in logo::LINES {
        for span in *line {
            weight += usize::from(span.rgb.0) + usize::from(span.ansi256);
            print!("{}", span.text);
        }
        println!();
    }
    eprintln!("{weight}");
}
"""

BOTH_MAIN = """mod logo;

fn main() {
    let count: usize = logo::LINES.iter().map(|line| line.len()).sum();
    eprintln!("spans={count}");
    logo::print_logo();
}
"""

DATA_DUMP_MAIN = """mod logo;

fn main() {
    for line in logo::LINES {
        let mut row = Vec::new();
        for span in *line {
            let (r, g, b) = span.rgb;
            let hex: String = span.text.bytes().map(|b| format!("{b:02x}")).collect();
            row.push(format!("{r},{g},{b},{},{hex}", span.ansi256));
        }
        println!("{}", row.join(";"));
    }
}
"""


def rust_blocks(guide: str) -> list[str]:
    return re.findall(r"```rust\n(.*?)```", guide, re.DOTALL)


def write_cargo_project(
    root: Path, module: str, mains: dict[str, str], edition: str = "2021"
) -> Path:
    (root / "src/logo").mkdir(parents=True)
    (root / "src/logo/mod.rs").write_text(module, encoding="utf-8", newline="\n")
    targets = []
    for name, source in mains.items():
        (root / f"src/{name}.rs").write_text(source, encoding="utf-8", newline="\n")
        targets.append(f'[[bin]]\nname = "{name}"\npath = "src/{name}.rs"\n')
    manifest = (
        f'[package]\nname = "logo_check"\nversion = "0.1.0"\nedition = "{edition}"\nautobins = false\n\n'
        '[lints.rust]\nunsafe_code = "forbid"\n\n' + "\n".join(targets)
    )
    (root / "Cargo.toml").write_text(manifest, encoding="utf-8", newline="\n")
    return root


@pytest.fixture
def target_dir(tmp_path_factory):
    return tmp_path_factory.mktemp("cargo-target")


def cargo(*args: str, cwd: Path, target_dir: Path) -> subprocess.CompletedProcess[str]:
    require_tool("cargo")
    env = {**os.environ, "CARGO_TARGET_DIR": str(target_dir)}
    result = subprocess.run(
        ["cargo", *args], cwd=cwd, env=env, capture_output=True, text=True, timeout=120
    )
    assert result.returncode == 0, f"cargo {args} failed:\n{result.stdout}\n{result.stderr}"
    return result


def assert_lints_clean(project: Path, target_dir: Path) -> None:
    require_tool("cargo-clippy")
    require_tool("rustfmt")
    cargo("clippy", "--offline", "--", "-D", "warnings", cwd=project, target_dir=target_dir)
    cargo("fmt", "--check", cwd=project, target_dir=target_dir)


def build(project: Path, target_dir: Path, *bins: str) -> dict[str, Path]:
    cargo("build", "--offline", cwd=project, target_dir=target_dir)
    return {name: target_dir / "debug" / name for name in bins}


def parse_dump(raw: bytes) -> list[list[tuple[str, tuple[int, int, int], int]]]:
    rows = []
    for line in raw.decode("utf-8").splitlines():
        row = []
        for item in line.split(";") if line else []:
            red, green, blue, ansi256, hex_text = item.split(",")
            text = bytes.fromhex(hex_text).decode("utf-8")
            row.append((text, (int(red), int(green), int(blue)), int(ansi256)))
        rows.append(row)
    return rows


def plain_spans(lines) -> list[list[tuple[str, tuple[int, int, int], int]]]:
    return [[(span.text, span.rgb, span.ansi256) for span in line] for line in lines]


def exported_module(directory: Path, font: str = FONT, mode: str = "diagonal") -> str:
    result = eject("rust", directory / "logo" / "mod.rs", font=font, mode=mode)
    assert result.exit_code == 0, result.output
    return (directory / "logo" / "mod.rs").read_text(encoding="utf-8")


def test_module_header_format_and_literal_escapes():
    special = "q\"\\'\t\x1b\x07\u202e\u00a0🚀"
    lines = [[spans.Span(special, (1, 2, 3), 4)], []]
    module = rust_scaffold.build_module(lines, mode="noise", colors=["#112233"])

    assert module.splitlines()[0] == f"// Generated with logolith: {URL}"
    assert "#![allow(dead_code)]" in module
    assert "#[rustfmt::skip]" in module
    assert "unsafe" not in module
    assert "\r" not in module
    assert module.endswith("\n") and not module.endswith("\n\n")
    for escape in (r"\u{9}", r"\u{1b}", r"\u{7}", r"\u{202e}", r"\u{a0}"):
        assert escape in module
    assert '\\"' in module and "\\\\" in module
    assert "🚀" in module
    assert "    &[]," in module
    assert "Span { text:" in module


def test_readme_guide_contract():
    guide = rust_scaffold.build_readme()
    assert f"Generated with [logolith]({PROJECT_URL})" in guide
    for text in (
        "src/logo/mod.rs",
        "`logo.txt`",
        "print_logo",
        "`LINES`",
        "1.70",
        "export",
        "classic Windows console",
    ):
        assert text in guide
    for variable in ("NO_COLOR", "TERM", "COLORTERM", "WT_SESSION", "TERM_PROGRAM"):
        assert f"`{variable}`" in guide
    blocks = rust_blocks(guide)
    assert len(blocks) >= 2
    assert "fn main()" in blocks[0] and "logo::print_logo()" in blocks[0]
    assert "fn main()" in blocks[1] and "logo::LINES" in blocks[1]


def test_matches_versioned_fixture(tmp_path):
    exported_module(tmp_path)
    assert_same_export(tmp_path / "logo" / "mod.rs", FIXTURE / "mod.rs")
    assert (tmp_path / "logo" / "README.md").read_bytes() == (FIXTURE / "README.md").read_bytes()
    assert {path.name for path in FIXTURE.iterdir()} == {"mod.rs", "README.md"}


@pytest.mark.toolchain
@pytest.mark.parametrize("mode", list(colorize.MODES))
def test_modes_preserve_art_and_colors(tmp_path, target_dir, mode):
    require_tool("rustc")
    module = exported_module(tmp_path, mode=mode)
    project = write_cargo_project(
        tmp_path / "crate", module, {"dump": DATA_DUMP_MAIN, "print": PRINT_ONLY_MAIN}
    )
    assert_lints_clean(project, target_dir)
    binaries = build(project, target_dir, "dump", "print")

    code, out, errors = run_program([str(binaries["dump"])], tmp_path, {}, terminal=False)
    assert (code, errors) == (0, b"")
    expected = expected_lines(mode=mode)
    assert parse_dump(out) == plain_spans(expected)
    art_text = "\n".join("".join(span.text for span in line) for line in expected)
    assert art_text == art.render("demo", FONT)

    terminal = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    actual = run_program([str(binaries["print"])], tmp_path, terminal)
    assert actual == (0, expected_output(expected, "truecolor"), b"")


@pytest.mark.toolchain
@pytest.mark.parametrize("font", HARD_FONTS)
def test_hard_fonts_compile_cleanly_and_keep_art(tmp_path, target_dir, font):
    require_tool("rustc")
    module = exported_module(tmp_path, font=font)
    project = write_cargo_project(
        tmp_path / "crate", module, {"dump": DATA_DUMP_MAIN, "print": PRINT_ONLY_MAIN}
    )
    assert_lints_clean(project, target_dir)
    binaries = build(project, target_dir, "dump", "print")

    code, out, errors = run_program([str(binaries["dump"])], tmp_path, {}, terminal=False)
    assert (code, errors) == (0, b"")
    expected = expected_lines(font=font)
    assert parse_dump(out) == plain_spans(expected)
    assert "\n".join("".join(s.text for s in line) for line in expected) == art.render("demo", font)

    actual = run_program([str(binaries["print"])], tmp_path, {"TERM": "xterm-256color"})
    assert actual == (0, expected_output(expected, "256"), b"")


@pytest.mark.toolchain
def test_bidi_controls_and_non_printables_round_trip(tmp_path, target_dir):
    require_tool("rustc")
    rows = [
        [spans.Span("a\"b\\c'", (10, 20, 30), 9), spans.Span("\u202e\u200b\x00\x7f", (1, 2, 3), 4)],
        [],
        [spans.Span("▌🚀\u00a0", (255, 0, 128), 201)],
    ]
    module = rust_scaffold.build_module(rows, mode="horizontal", colors=["#ff0000"])
    project = write_cargo_project(tmp_path / "crate", module, {"dump": DATA_DUMP_MAIN})
    assert_lints_clean(project, target_dir)
    binary = build(project, target_dir, "dump")["dump"]

    code, out, errors = run_program([str(binary)], tmp_path, {}, terminal=False)
    assert (code, errors) == (0, b"")
    assert parse_dump(out) == plain_spans(rows)


@pytest.fixture(scope="module")
def logo_program(tmp_path_factory):
    require_tool("cargo")
    require_tool("rustc")
    directory = tmp_path_factory.mktemp("logo-program")
    module = exported_module(directory)
    project = write_cargo_project(
        directory / "crate",
        module,
        {"print": PRINT_ONLY_MAIN, "continue": CONTINUE_MAIN},
    )
    cargo(
        "build",
        "--offline",
        cwd=project,
        target_dir=directory / "target",
    )
    binary_dir = directory / "target" / "debug"
    return directory, binary_dir


@pytest.mark.toolchain
@pytest.mark.parametrize(("env", "depth"), TERMINALS)
def test_print_logo_on_pseudo_terminal(logo_program, env, depth):
    directory, binary_dir = logo_program
    actual = run_program([str(binary_dir / "print")], directory, env)
    assert actual == (0, expected_output(expected_lines(), depth), b"")


@pytest.mark.toolchain
@pytest.mark.parametrize(
    "env",
    [
        {"TERM": "xterm-256color", "COLORTERM": "truecolor"},
        {"TERM": "xterm-256color"},
        {"WT_SESSION": "id"},
        {"TERM_PROGRAM": "vscode"},
    ],
)
def test_redirected_output_is_empty_and_program_continues(logo_program, env):
    directory, binary_dir = logo_program
    actual = run_program([str(binary_dir / "continue")], directory, env, terminal=False)
    assert actual == (0, b"", b"after logo\n")


@pytest.mark.toolchain
def test_closed_terminal_does_not_panic(logo_program):
    # Rust sees that the terminal is gone, so this does not reach the write itself.
    require_tool("cargo")
    directory, binary_dir = logo_program
    master, slave = pty.openpty()
    os.close(master)
    process = subprocess.Popen(
        [str(binary_dir / "print")],
        cwd=directory,
        env={"PATH": os.environ["PATH"], "TERM": "xterm-256color"},
        stdin=subprocess.DEVNULL,
        stdout=slave,
        stderr=subprocess.PIPE,
    )
    os.close(slave)
    errors = process.stderr.read()
    process.stderr.close()
    assert process.wait(timeout=10) == 0
    assert errors == b""


@pytest.mark.toolchain
def test_prints_without_logo_txt_anywhere_near(logo_program, tmp_path):
    directory, binary_dir = logo_program
    assert not (directory / "logo.txt").exists()
    assert not (tmp_path / "logo.txt").exists()
    env = {"TERM": "xterm-256color", "COLORTERM": "24bit"}
    actual = run_program([str(binary_dir / "print")], tmp_path, env)
    assert actual == (0, expected_output(expected_lines(), "truecolor"), b"")


@pytest.mark.toolchain
def test_guide_examples_work_as_written(tmp_path, target_dir):
    require_tool("rustc")
    exported_module(tmp_path)
    guide = (tmp_path / "logo" / "README.md").read_text(encoding="utf-8")
    print_example, draw_example = rust_blocks(guide)[:2]

    # Only mod.rs and main.rs: no logo.txt is copied into this project.
    project = write_cargo_project(
        tmp_path / "example",
        (tmp_path / "logo" / "mod.rs").read_text(encoding="utf-8"),
        {"main": print_example, "draw": draw_example},
    )
    assert_lints_clean(project, target_dir)
    binaries = build(project, target_dir, "main", "draw")

    expected = expected_lines()
    truecolor = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    assert run_program([str(binaries["main"])], tmp_path, truecolor) == (
        0,
        expected_output(expected, "truecolor"),
        b"",
    )
    assert run_program([str(binaries["main"])], tmp_path, {"TERM": "xterm-256color"}) == (
        0,
        expected_output(expected, "256"),
        b"",
    )
    assert run_program([str(binaries["main"])], tmp_path, truecolor, terminal=False) == (
        0,
        b"",
        b"",
    )

    drawn = ""
    for line in expected:
        for span in line:
            drawn += f"\x1b[1;38;2;{span.rgb[0]};{span.rgb[1]};{span.rgb[2]}m{span.text}"
        drawn += "\x1b[0m\n"
    code, out, errors = run_program([str(binaries["draw"])], tmp_path, {}, terminal=False)
    assert (code, out, errors) == (0, drawn.encode("utf-8"), b"")


@pytest.mark.toolchain
@pytest.mark.parametrize("edition", ["2018", "2021", "2024"])
def test_lints_clean_for_all_usages_and_editions(tmp_path, target_dir, edition):
    require_tool("rustc")
    module = exported_module(tmp_path)
    guide = rust_scaffold.build_readme()
    draw_example = rust_blocks(guide)[1]
    project = write_cargo_project(
        tmp_path / edition,
        module,
        {
            "print_only": PRINT_ONLY_MAIN,
            "data_only": DATA_ONLY_MAIN,
            "both": BOTH_MAIN,
            "draw": draw_example,
        },
        edition=edition,
    )
    assert_lints_clean(project, target_dir)
    binaries = build(project, target_dir, "print_only", "data_only", "both")

    expected = expected_lines()
    text = "\n".join("".join(span.text for span in line) for line in expected) + "\n"
    code, out, _ = run_program([str(binaries["data_only"])], tmp_path, {}, terminal=False)
    assert (code, out.decode("utf-8")) == (0, text)

    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    assert run_program([str(binaries["print_only"])], tmp_path, env) == (
        0,
        expected_output(expected, "truecolor"),
        b"",
    )
    code, out, errors = run_program([str(binaries["both"])], tmp_path, env)
    assert (code, out) == (0, expected_output(expected, "truecolor"))
    assert errors.startswith(b"spans=")
