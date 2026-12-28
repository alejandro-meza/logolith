"""The version and the command that every exported file records."""

import json
import re
import shlex
from pathlib import Path

import pytest
from typer.testing import CliRunner

from logolith import __version__, provenance
from logolith.cli import app

runner = CliRunner()

#: File, extra options and start of a comment of each format.
FORMATS = {
    "python": ("demo_cli/logo/__init__.py", ["--package", "demo_cli"], "#"),
    "bash": ("logo/logo.sh", [], "#"),
    "rust": ("src/logo/mod.rs", [], "//"),
    "javascript": ("src/logo/index.js", [], "//"),
    "typescript": ("src/logo/index.ts", [], "//"),
    "go": ("internal/logo/logo.go", [], "//"),
    "json": ("logo.json", [], None),
}


def recorded_command(source: str, comment: str | None) -> str:
    """The command as a reader would copy it."""
    if comment is None:
        return json.loads(source)["command"]
    lines = re.findall(
        rf"^{comment}   (.*)$", source.split("run from the project root:\n")[1], re.M
    )
    return "\n".join(lines)


def arguments(command: str) -> list[str]:
    program, *args = shlex.split(command.replace("\\\n", " "))
    assert program == "logolith"
    return args


@pytest.fixture
def repository(tmp_path, monkeypatch):
    root = tmp_path / "project"
    (root / ".git").mkdir(parents=True)
    monkeypatch.chdir(root)
    return root


def snapshot(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("output_format", FORMATS)
def test_the_recorded_command_generates_the_same_files(repository, output_format):
    name, extra, comment = FORMATS[output_format]
    mode = "vertical" if output_format == "bash" else "noise"
    args = ["eject", "my cli's", "--format", output_format, *extra, "--font", "slant"]
    args += ["--mode", mode, "--seed", "7", "--colors", "#ea580c, #7c3aed", "-o", name]
    args += ["--resource-out", "art/logo.txt", "--readme-out", "art/README.md"]
    assert runner.invoke(app, args).exit_code == 0
    before = snapshot(repository)
    assert len(before) == 3

    source = (repository / name).read_text(encoding="utf-8")
    assert f"{__version__.partition('+')[0]}" in source
    command = recorded_command(source, comment)
    for path in before:
        (repository / path).unlink()
    result = runner.invoke(app, arguments(command))
    assert result.exit_code == 0, result.output
    assert snapshot(repository) == before


def test_a_variant_of_a_manifest_does_not_need_the_manifest_again(repository):
    sheet = ["sheet", "demo", "--blend", "#0369a1:#7dd3fc", "--mode", "diagonal"]
    assert runner.invoke(app, [*sheet, "--no-color", "--manifest", "m.json"]).exit_code == 0
    args = ["eject", "--format", "rust", "--manifest", "m.json", "--pick", "2"]
    source = runner.invoke(app, args).stdout
    (repository / "m.json").unlink()
    command = recorded_command(source, "//")
    assert "manifest" not in command and "--font smblock" in command
    assert runner.invoke(app, arguments(command)).stdout == source


def test_runtime_and_resource_path_are_recorded():
    args = ["eject", "demo", "--package", "p", "--colors", "#2563eb", "--runtime"]
    source = runner.invoke(app, [*args, "--resource-rel", "art/logo.txt"]).stdout
    command = recorded_command(source, "#")
    assert "--runtime" in command and "--resource-rel art/logo.txt" in command
    assert runner.invoke(app, arguments(command)).stdout == source


def test_paths_start_at_the_root_of_the_project(repository, monkeypatch):
    (repository / "deep").mkdir()
    monkeypatch.chdir(repository / "deep")
    absolute = repository / "src" / "logo" / "mod.rs"
    args = ["eject", "demo", "--format", "rust", "--colors", "#2563eb", "-o", str(absolute)]
    assert runner.invoke(app, [*args, "--readme-out", "../../outside.md"]).exit_code == 0
    source = absolute.read_text(encoding="utf-8")
    assert "-o src/logo/mod.rs" in source
    assert "--readme-out outside.md" in source
    assert str(repository.parent) not in source


@pytest.mark.parametrize("wordmark", ["a\nimport os", "a'\n// x", "\u2028b", "--demo"])
def test_a_strange_text_stays_inside_the_comment(wordmark):
    command = provenance.eject_command(wordmark, font="slant", mode="zones", colors=["#2563eb"])
    stamped = provenance.stamp("first\nrest\n", command, comment="#").splitlines()
    assert stamped[0] == "first" and stamped[-1] == "rest"
    assert all(line.startswith("# ") for line in stamped[1:-1])


def test_a_text_that_looks_like_an_option_can_be_run_again():
    args = ["eject", "--format", "json", "--colors", "#2563eb", "--", "--demo"]
    source = runner.invoke(app, args).stdout
    assert runner.invoke(app, arguments(json.loads(source)["command"])).stdout == source
