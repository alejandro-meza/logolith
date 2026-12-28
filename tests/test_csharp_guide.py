"""Contract and end-to-end build of the integration guide of `eject --format csharp`."""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from csharp_tools import CSharpApp
from native_export import (
    URL,
    assert_same_export,
    eject,
    expected_lines,
    expected_output,
    require_tool,
)

from logolith import csharp_scaffold, provenance, spans

FIXTURE = Path(__file__).parent / "fixtures" / "eject" / "csharp_diagonal"

#: (target framework, C# language version or None for the SDK default)
TARGETS = [("net8.0", "9.0"), ("net10.0", None)]


def csharp_blocks(guide: str) -> list[str]:
    return re.findall(r"```csharp\n(.*?)```", guide, re.DOTALL)


def installed_majors(dotnet: str, flag: str) -> set[int]:
    result = subprocess.run([dotnet, flag], capture_output=True, text=True, timeout=60)
    majors = set()
    for line in result.stdout.splitlines():
        if flag == "--list-runtimes" and not line.startswith("Microsoft.NETCore.App "):
            continue
        match = re.search(r"(\d+)\.\d+\.\d+", line)
        if match:
            majors.add(int(match.group(1)))
    return majors


def csproj(target_framework: str, lang_version: str | None) -> str:
    properties = {
        "OutputType": "Exe",
        "TargetFramework": target_framework,
        "AssemblyName": "GuideExample",
        "Nullable": "enable",
        "ImplicitUsings": "disable",
        "TreatWarningsAsErrors": "true",
        "AnalysisMode": "All",
        "EnforceCodeStyleInBuild": "true",
        "IsAotCompatible": "true",
    }
    if lang_version is not None:
        properties["LangVersion"] = lang_version
    rows = "".join(f"    <{key}>{value}</{key}>\n" for key, value in properties.items())
    return (
        '<Project Sdk="Microsoft.NET.Sdk">\n'
        f"  <PropertyGroup>\n{rows}  </PropertyGroup>\n"
        "</Project>\n"
    )


def build_block(
    root: Path, logo_source: bytes, code: str, target_framework: str, lang_version: str | None
) -> CSharpApp:
    dotnet = require_tool("dotnet")
    (root / "Logo").mkdir(parents=True)
    (root / "Logo" / "Logo.cs").write_bytes(logo_source)
    (root / "Program.cs").write_text(code, encoding="utf-8")
    (root / f"{target_framework}.csproj").write_text(
        csproj(target_framework, lang_version), encoding="utf-8"
    )
    env = {
        **os.environ,
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        "DOTNET_NOLOGO": "1",
        "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1",
    }
    result = subprocess.run(
        [dotnet, "build", "-c", "Release"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    dll = root / "bin" / "Release" / target_framework / "GuideExample.dll"
    return CSharpApp(root, dotnet, dll, {})


def test_readme_covers_integration_rules():
    guide = csharp_scaffold.build_readme()
    for text in (
        f"Generated with [logolith]({URL})",
        "Logo/Logo.cs",
        "`internal static class`",
        "global namespace",
        "Logo.Print()",
        "Logo.Lines",
        "Logo.Width",
        ".NET 8",
        ".NET 10",
        "C# 9",
        "classic Windows console",
        "`logo.txt`",
        "only a readable reference",
        "does not read it",
        "line that only has spaces",
        "logolith eject",
    ):
        assert text in guide, text
    for variable in ("NO_COLOR", "TERM", "COLORTERM", "WT_SESSION", "TERM_PROGRAM"):
        assert f"`{variable}`" in guide, variable
    assert "{project_url}" not in guide and "{{" not in guide and "}}" not in guide
    assert "## Generating it again" not in guide

    blocks = csharp_blocks(guide)
    assert len(blocks) == 2
    assert "static void Main()" in blocks[0] and "Logo.Print();" in blocks[0]
    assert "static void Main()" in blocks[1] and "Logo.Lines" in blocks[1]


def test_width_constant_matches_the_art():
    expected = spans.width(expected_lines())
    fixture_source = (FIXTURE / "Logo.cs").read_text(encoding="utf-8")
    assert f"public const int Width = {expected};" in fixture_source


def test_fixture_matches_eject_and_appends_regeneration_section(tmp_path):
    output = tmp_path / "Logo.cs"
    result = eject("csharp", output)
    assert result.exit_code == 0, result.output
    assert_same_export(output, FIXTURE / "Logo.cs")
    readme = (tmp_path / "README.md").read_bytes()
    assert readme == (FIXTURE / "README.md").read_bytes()
    expected_guide = provenance.stamp_guide(
        csharp_scaffold.build_readme(), Path("Logo.cs"), comment="//"
    ).encode("utf-8")
    assert readme == expected_guide
    assert "## Generating it again" in readme.decode("utf-8")


@pytest.fixture(scope="module", params=TARGETS)
def guide_programs(request, tmp_path_factory):
    dotnet = require_tool("dotnet")
    target_framework, lang_version = request.param
    major = int(target_framework.removeprefix("net").split(".")[0])
    if major not in installed_majors(dotnet, "--list-sdks"):
        pytest.skip(f"No .NET {major} SDK installed")
    if major not in installed_majors(dotnet, "--list-runtimes"):
        pytest.skip(f"No .NET {major} runtime installed")

    directory = tmp_path_factory.mktemp(f"guide-{target_framework}")
    export_dir = directory / "export"
    result = eject("csharp", export_dir / "Logo.cs")
    assert result.exit_code == 0, result.output
    assert (export_dir / "logo.txt").is_file()
    guide = (export_dir / "README.md").read_text(encoding="utf-8")
    blocks = csharp_blocks(guide)
    assert len(blocks) == 2

    logo_source = (export_dir / "Logo.cs").read_bytes()
    # Only Logo.cs is copied into each project: logo.txt stays in export_dir.
    print_app = build_block(
        directory / "print", logo_source, blocks[0], target_framework, lang_version
    )
    draw_app = build_block(
        directory / "draw", logo_source, blocks[1], target_framework, lang_version
    )
    assert not (print_app.root / "logo.txt").exists()
    assert not (draw_app.root / "logo.txt").exists()
    return print_app, draw_app


@pytest.mark.toolchain
@pytest.mark.skipif(sys.platform == "win32", reason="PTY runs are Unix only")
@pytest.mark.parametrize(
    ("env", "depth"),
    [
        ({"TERM": "xterm-256color", "COLORTERM": "truecolor"}, "truecolor"),
        ({"TERM": "xterm-256color", "COLORTERM": "24bit"}, "truecolor"),
        ({"TERM": "xterm-256color"}, "256"),
        ({"WT_SESSION": "id"}, "truecolor"),
    ],
)
def test_guide_print_block_prints_expected_colors(guide_programs, env, depth):
    print_app, _ = guide_programs
    assert print_app.run(env=env, terminal=True) == (
        0,
        expected_output(expected_lines(), depth),
        b"",
    )


@pytest.mark.toolchain
@pytest.mark.skipif(sys.platform == "win32", reason="PTY runs are Unix only")
@pytest.mark.parametrize(
    "env",
    [
        {"TERM": "xterm-256color", "COLORTERM": "truecolor", "NO_COLOR": "1"},
        {"TERM": "dumb"},
        {"TERM": ""},
        {},
    ],
)
def test_guide_print_block_prints_nothing_on_a_terminal(guide_programs, env):
    print_app, _ = guide_programs
    assert print_app.run(env=env, terminal=True) == (
        0,
        expected_output(expected_lines(), None),
        b"",
    )


@pytest.mark.toolchain
def test_guide_print_block_prints_nothing_when_redirected(guide_programs):
    print_app, _ = guide_programs
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    assert print_app.run(env=env, terminal=False) == (
        0,
        expected_output(expected_lines(), None),
        b"",
    )


@pytest.mark.toolchain
def test_guide_draw_block_draws_by_hand(guide_programs):
    _, draw_app = guide_programs
    assert draw_app.run(env={}, terminal=False) == (
        0,
        expected_output(expected_lines(), "truecolor"),
        b"",
    )
