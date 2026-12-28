"""The Bash logo written by `eject --format bash`."""

import os
import pty
import re
import select
import shutil
import subprocess
from pathlib import Path

import pytest
from native_export import without_command
from rich.color import Color, ColorSystem
from typer.testing import CliRunner

from logolith import art, bash_scaffold, colorize
from logolith.cli import app

BASH = "/bin/bash"
URL = "https://github.com/alejandro-meza/logolith"
COLORS = ["#2563eb", "#0f766e"]
runner = CliRunner()


def eject(directory: Path, *extra: str, font: str = "smblock"):
    logo = directory / "logo"
    return runner.invoke(
        app,
        [
            "eject",
            "demo",
            "--format",
            "bash",
            "--colors",
            ",".join(COLORS),
            "--font",
            font,
            "-o",
            str(logo / "logo.sh"),
            "--resource-out",
            str(logo / "logo.txt"),
            "--readme-out",
            str(logo / "README.md"),
            *extra,
        ],
    )


@pytest.fixture
def project(tmp_path):
    result = eject(tmp_path)
    assert result.exit_code == 0, result.output
    return tmp_path


def run_bash(code: str, cwd: Path, *, terminal: bool = True, **env: str):
    """Run real Bash, on a pseudo-terminal unless told otherwise."""
    environment = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", **env}
    if not terminal:
        result = subprocess.run(
            [BASH, "-c", code], cwd=cwd, env=environment, capture_output=True, timeout=20
        )
        return result.returncode, result.stdout, result.stderr
    master, slave = pty.openpty()
    try:
        result = subprocess.run(
            [BASH, "-c", code],
            cwd=cwd,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=slave,
            stderr=subprocess.PIPE,
            timeout=20,
        )
        output = b""
        # The slave stays open while reading: macOS drops pending data on close.
        while select.select([master], [], [], 0.1)[0]:
            output += os.read(master, 65536)
    finally:
        os.close(slave)
        os.close(master)
    return result.returncode, output.replace(b"\r\n", b"\n"), result.stderr


def expected_output(system: ColorSystem, font: str = "smblock") -> bytes:
    """What the sample sheet shows, one color per line."""
    logo = art.render("demo", font)
    text = colorize.render(logo, COLORS, "vertical")
    output, offset = "", 0
    for line in logo.splitlines():
        style = next(str(span.style) for span in text.spans if span.start == offset)
        color = Color.parse(style.removeprefix("bold ")).downgrade(system)
        output += f"\033[1;{';'.join(color.get_ansi_codes())}m{line}\033[0m\n"
        offset += len(line) + 1
    return output.encode()


@pytest.mark.parametrize("colors", [["#2563eb"], COLORS, ["#2563eb", "#1a6cac", "#0f766e"]])
def test_line_colors_match_the_sheet(colors):
    logo = art.render("demo", "slant")
    lines = logo.splitlines()
    text = colorize.render(logo, colors, "vertical")
    starts = [sum(len(line) + 1 for line in lines[:row]) for row in range(len(lines))]
    sheet = [next(str(s.style) for s in text.spans if s.start == start) for start in starts]
    resolved = bash_scaffold.line_colors(logo, colors)
    assert [f"bold {color.name}" for color in resolved] == sheet


def test_script_rejects_an_empty_palette_or_logo():
    with pytest.raises(ValueError):
        bash_scaffold.build_script("x", colors=[])
    with pytest.raises(ValueError):
        bash_scaffold.build_script("  \n", colors=COLORS)


def test_eject_writes_the_complete_directory(project):
    logo = project / "logo"
    assert sorted(path.name for path in logo.iterdir()) == ["README.md", "logo.sh", "logo.txt"]
    assert (logo / "logo.txt").read_text(encoding="utf-8") == art.render("demo", "smblock") + "\n"
    script = (logo / "logo.sh").read_text(encoding="utf-8")
    assert script.splitlines()[0] == f"# Generated with logolith: {URL}"
    assert f"[logolith]({URL})" in (logo / "README.md").read_text(encoding="utf-8")


def test_eject_messages_name_the_bash_function(tmp_path):
    result = eject(tmp_path)
    assert "print_logo" in result.stderr
    assert "render_logo" not in result.stderr


def test_eject_prints_the_script_without_an_output():
    result = runner.invoke(app, ["eject", "demo", "--format", "bash", "--colors", "#2563eb"])
    assert result.exit_code == 0, result.output
    logo = art.render("demo", "slant")
    script = bash_scaffold.build_script(logo, colors=["#2563eb"])
    assert without_command(result.stdout) == script


@pytest.mark.parametrize("mode", [mode for mode in colorize.MODES if mode != "vertical"])
def test_eject_rejects_other_modes(tmp_path, mode):
    result = eject(tmp_path, "--mode", mode)
    assert result.exit_code == 1
    assert "only supports the 'vertical' mode" in " ".join(result.stderr.split())
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("mode", "code"), [("vertical", 0), ("diagonal", 1)])
def test_eject_checks_the_mode_of_the_manifest(tmp_path, mode, code):
    manifest = tmp_path / "manifest.json"
    sheet_args = ["sheet", "demo", "--color", "#2563eb", "--font", "smblock", "--no-color"]
    result = runner.invoke(app, [*sheet_args, "--mode", mode, "--manifest", str(manifest)])
    assert result.exit_code == 0, result.output
    script = tmp_path / "logo.sh"
    args = ["eject", "--format", "bash", "--manifest", str(manifest), "--pick", "1"]
    result = runner.invoke(app, [*args, "-o", str(script)])
    assert result.exit_code == code, result.output
    assert script.exists() is (code == 0)


@pytest.mark.parametrize(
    "option", [["--runtime"], ["--package", "demo_cli"], ["--resource-rel", "logo/logo.txt"]]
)
def test_eject_rejects_python_only_options(tmp_path, option):
    result = eject(tmp_path, *option)
    assert result.exit_code == 1
    assert option[0] in result.stderr
    assert not list(tmp_path.iterdir())


def test_eject_python_still_requires_a_package():
    result = runner.invoke(app, ["eject", "demo", "--colors", "#2563eb"])
    assert result.exit_code == 2
    # Typer forces color on GitHub Actions, which splits the option name.
    assert "--package" in re.sub(r"\x1b\[[0-9;]*m", "", result.stderr)


def test_sourcing_defines_the_function_and_prints_nothing(project):
    code = 'source logo/logo.sh; [ "$(type -t print_logo)" = function ]'
    assert run_bash(code, project, TERM="xterm") == (0, b"", b"")


@pytest.mark.parametrize("font", ["smblock", "slant"])
@pytest.mark.parametrize("colorterm", ["truecolor", "24bit"])
def test_truecolor_terminal_matches_the_sheet(tmp_path, font, colorterm):
    assert eject(tmp_path, font=font).exit_code == 0
    actual = run_bash(
        "source logo/logo.sh; print_logo", tmp_path, TERM="xterm", COLORTERM=colorterm
    )
    assert actual == (0, expected_output(ColorSystem.TRUECOLOR, font), b"")


def test_other_terminals_use_the_256_color_palette(project):
    code, output, errors = run_bash("source logo/logo.sh; print_logo", project, TERM="xterm")
    assert (code, errors) == (0, b"")
    assert output == expected_output(ColorSystem.EIGHT_BIT)
    assert b"38;2;" not in output


def test_redirected_output_stays_empty(project):
    actual = run_bash("source logo/logo.sh; print_logo", project, terminal=False, TERM="xterm")
    assert actual == (0, b"", b"")


@pytest.mark.parametrize("env", [{"TERM": "xterm", "NO_COLOR": "1"}, {"TERM": "dumb"}])
def test_disabled_color_prints_nothing(project, env):
    assert run_bash("source logo/logo.sh; print_logo", project, **env) == (0, b"", b"")


def test_logo_is_found_after_changing_directory(project):
    # CDPATH makes `cd` print the directory it resolves to.
    code = "source logo/logo.sh; cd /; print_logo"
    actual = run_bash(code, project, TERM="xterm", CDPATH=str(project))
    assert actual == (0, expected_output(ColorSystem.EIGHT_BIT), b"")


@pytest.mark.parametrize("term", [None, "xterm"])
def test_strict_mode_survives(project, term):
    code = "set -euo pipefail; unset COLORTERM NO_COLOR"
    code += "; unset TERM" if term is None else f"; TERM={term}"
    code += "; source logo/logo.sh; print_logo; echo done"
    status, output, errors = run_bash(code, project)
    assert (status, errors) == (0, b"")
    logo = b"" if term is None else expected_output(ColorSystem.EIGHT_BIT)
    assert output == logo + b"done\n"


def test_missing_art_prints_nothing(project):
    (project / "logo" / "logo.txt").unlink()
    code = "set -euo pipefail; source logo/logo.sh; print_logo"
    assert run_bash(code, project, TERM="xterm") == (0, b"", b"")


def test_guide_example_works_as_written(project):
    guide = (project / "logo" / "README.md").read_text(encoding="utf-8")
    example = re.search(r"```bash\n(.*?)```", guide, re.DOTALL).group(1)
    (project / "cli").write_text(example, encoding="utf-8")
    actual = run_bash(f'{BASH} "{project}/cli"', Path("/"), TERM="xterm")
    assert actual == (0, expected_output(ColorSystem.EIGHT_BIT), b"")


@pytest.mark.skipif(shutil.which("shellcheck") is None, reason="shellcheck is not installed")
def test_script_passes_shellcheck(project):
    result = subprocess.run(
        ["shellcheck", str(project / "logo" / "logo.sh")], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stdout
