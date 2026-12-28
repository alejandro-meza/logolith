"""What `eject` does the same way in every format with its colors resolved."""

import json

import pytest
from native_export import COLORS, URL, eject, without_command
from typer.testing import CliRunner

from logolith import art, colorize, spans
from logolith.cli import SPAN_FORMATS, EjectFormat, app

runner = CliRunner()

#: File name and the function that the final message names.
NATIVE = {
    "rust": ("mod.rs", "print_logo()"),
    "javascript": ("index.js", "printLogo()"),
    "typescript": ("index.ts", "printLogo()"),
    "go": ("logo.go", "logo.Print()"),
    "c": ("logo.h", "logo_print()"),
    "csharp": ("Logo.cs", "Logo.Print()"),
    "powershell": ("logo.ps1", "Show-Logo"),
}
ALL_FORMATS = [*NATIVE, "json"]


@pytest.mark.parametrize("output_format", NATIVE)
def test_eject_writes_the_complete_directory(tmp_path, output_format):
    name, function = NATIVE[output_format]
    logo = tmp_path / "logo"
    result = eject(output_format, logo / name)
    assert result.exit_code == 0, result.output
    assert {path.name for path in logo.iterdir()} == {"README.md", "logo.txt", name}
    assert (logo / "logo.txt").read_text(encoding="utf-8") == art.render("demo", "smblock") + "\n"
    source = (logo / name).read_bytes().decode()
    assert URL in source.splitlines()[0]
    assert "\r" not in source
    assert source.endswith("\n") and not source.endswith("\n\n")
    guide = (logo / "README.md").read_text(encoding="utf-8")
    assert f"[logolith]({URL})" in guide
    assert "`logo.txt`" in guide
    for variable in ("NO_COLOR", "TERM", "COLORTERM", "WT_SESSION", "TERM_PROGRAM"):
        assert f"`{variable}`" in guide
    assert function in result.stderr
    assert "render_logo" not in result.stderr


@pytest.mark.parametrize("output_format", NATIVE)
def test_eject_prints_only_the_file_without_an_output(tmp_path, output_format):
    args = ["eject", "demo", "--format", output_format, "--colors", ",".join(COLORS)]
    to_stdout = runner.invoke(app, args)
    to_file = runner.invoke(app, [*args, "-o", str(tmp_path / "logo")])
    assert (to_stdout.exit_code, to_file.exit_code) == (0, 0)
    in_file = (tmp_path / "logo").read_bytes().decode()
    assert without_command(to_stdout.stdout) == without_command(in_file)
    default = runner.invoke(app, [*args, "--mode", colorize.DEFAULT_MODE])
    assert to_stdout.stdout == default.stdout


@pytest.mark.parametrize("output_format", ALL_FORMATS)
def test_eject_respects_the_variant_of_a_manifest(tmp_path, output_format):
    manifest = tmp_path / "manifest.json"
    args = ["sheet", "demo", "--color", "#2563eb", "--font", "smblock", "--no-color"]
    args += ["--mode", "noise", "--seed", "7", "--manifest", str(manifest)]
    assert runner.invoke(app, args).exit_code == 0
    variant = json.loads(manifest.read_text(encoding="utf-8"))["variants"][0]

    args = ["eject", "--format", output_format, "--manifest", str(manifest), "--pick", "1"]
    chosen = runner.invoke(app, args)
    assert chosen.exit_code == 0, chosen.output
    assert runner.invoke(app, args).stdout == chosen.stdout
    args = ["eject", "demo", "--format", output_format, "--font", "smblock", "--mode", "noise"]
    args += ["--colors", ",".join(variant["gradient_left_to_right"]), "--seed"]
    assert runner.invoke(app, [*args, "7"]).stdout == chosen.stdout
    assert runner.invoke(app, [*args, "8"]).stdout != chosen.stdout


@pytest.mark.parametrize("output_format", ALL_FORMATS)
@pytest.mark.parametrize(
    "option", [["--runtime"], ["--package", "demo_cli"], ["--resource-rel", "logo/logo.txt"]]
)
def test_eject_rejects_python_only_options(tmp_path, output_format, option):
    result = eject(output_format, tmp_path / "logo", *option)
    assert result.exit_code == 1
    message = " ".join(result.stderr.split())
    assert option[0] in message
    assert f"--format {output_format}" in message
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("output_format", ALL_FORMATS)
@pytest.mark.parametrize("text", ["__TABLES__", "@LINES@", "{project_url}", "@WIDTH@ __WIDTH__"])
def test_art_that_looks_like_a_placeholder_is_kept(output_format, text):
    line = [spans.Span(text, (1, 2, 3), 16)]
    export = SPAN_FORMATS[EjectFormat(output_format)]
    source = export.build_module([line], mode="zones", colors=COLORS)
    assert text in source
    # The rest of the file is the same as with any other art of that width.
    other = [spans.Span("x" * len(text), (1, 2, 3), 16)]
    assert source.replace(text, "x" * len(text)) == export.build_module(
        [other], mode="zones", colors=COLORS
    )
