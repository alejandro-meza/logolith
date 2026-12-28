"""The C# export inside strict .NET 8 and .NET 10 projects (analyzers and integration)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import uuid
from pathlib import Path

import pytest
from csharp_tools import CSharpProject, parse_data, strip_startup
from native_export import (
    FONT,
    HARD_FONTS,
    HARD_LINES,
    TERMINALS,
    eject,
    expected_lines,
    expected_output,
    require_tool,
    run_program,
)

from logolith import csharp_scaffold, spans

STRICT_PROPERTIES = {
    "Nullable": "enable",
    "ImplicitUsings": "disable",
    "TreatWarningsAsErrors": "true",
    "AnalysisMode": "All",
    "EnforceCodeStyleInBuild": "true",
    "GenerateDocumentationFile": "true",
    "IsAotCompatible": "true",
    "EnableTrimAnalyzer": "true",
    "EnableAOTAnalyzer": "true",
    "EnableSingleFileAnalyzer": "true",
}

DATA_DUMP_PROGRAM = """using System;
using System.Globalization;
using System.Text;

internal static class Program
{
    private static void Main()
    {
        StringBuilder output = new StringBuilder();
        output.Append("W ").Append(Logo.Width.ToString(CultureInfo.InvariantCulture)).Append('\\n');
        foreach (var line in Logo.Lines)
        {
            bool first = true;
            foreach (Logo.Span span in line)
            {
                if (!first) output.Append(' ');
                first = false;
                output.Append(span.R.ToString(CultureInfo.InvariantCulture)).Append(',');
                output.Append(span.G.ToString(CultureInfo.InvariantCulture)).Append(',');
                output.Append(span.B.ToString(CultureInfo.InvariantCulture)).Append(',');
                output.Append(span.Ansi256.ToString(CultureInfo.InvariantCulture)).Append(',');
                output.Append(Convert.ToBase64String(Encoding.UTF8.GetBytes(span.Text)));
            }
            output.Append('\\n');
        }
        Console.Out.Write(output.ToString());
        Console.Out.Flush();
        Console.Error.Write("culture=[" + CultureInfo.CurrentCulture.Name + "]\\n");
    }
}
"""

PRINT_ONLY_PROGRAM = """internal static class Program
{
    private static void Main()
    {
        Logo.Print();
    }
}
"""

BOTH_PROGRAM = """internal static class Program
{
    private static void Main()
    {
        int spans = 0;
        foreach (var line in Logo.Lines)
        {
            foreach (Logo.Span span in line)
            {
                spans += 1 + span.R + span.G + span.B + span.Ansi256;
            }
        }
        Logo.Print();
        global::System.Console.Error.Write(string.Format(
            global::System.Globalization.CultureInfo.InvariantCulture, "{0}:{1}\\n", Logo.Width, spans));
    }
}
"""

SPAN_INTEROP_PROGRAM = """internal static class Program
{
    private static void Main()
    {
        Span<char> buffer = stackalloc char[32];
        buffer.Clear();
        int length = Logo.Width % (buffer.Length - 1) + 1;
        Span<char> slice = buffer.Slice(0, length);
        slice.Fill('z');
        int characters = 0;
        foreach (var line in Logo.Lines)
        {
            foreach (Logo.Span piece in line)
            {
                ReadOnlySpan<char> text = piece.Text.AsSpan();
                characters += text.Length;
            }
        }
        global::System.Console.Out.Write(slice.ToString() + "\\n");
        global::System.Console.Out.Flush();
        global::System.Console.Error.Write(characters.ToString(
            global::System.Globalization.CultureInfo.InvariantCulture) + "\\n");
        Logo.Print();
    }
}
"""

WIDGET_SOURCE = """namespace Acme.Branding
{
    /// <summary>A public API backed by the internal logo of the library.</summary>
    public sealed class Widget
    {
        private readonly string _label;

        /// <summary>Creates a widget with a label.</summary>
        /// <param name="label">Label shown by Describe.</param>
        public Widget(string label)
        {
            _label = label;
        }

        /// <summary>Width of the logo in columns.</summary>
        public static int LogoWidth
        {
            get { return Logo.Width; }
        }

        /// <summary>Describes the widget and the logo.</summary>
        /// <returns>Label, width and line count.</returns>
        public string Describe()
        {
            return string.Format(
                global::System.Globalization.CultureInfo.InvariantCulture,
                "{0}:{1}:{2}", _label, Logo.Width, Logo.Lines.Count);
        }

        /// <summary>Prints the logo on an interactive terminal.</summary>
        public static void Show()
        {
            Logo.Print();
        }
    }
}
"""

CONSUMER_PROGRAM = """using System;
using System.Globalization;
using Acme.Branding;

internal static class Program
{
    private static void Main()
    {
        var widget = new Widget("brand");
        Span<char> buffer = stackalloc char[6];
        "widget".AsSpan().CopyTo(buffer);
        string line = string.Format(
            CultureInfo.InvariantCulture,
            "{0}|{1}|{2}|{3}\\n",
            widget.Describe(), Widget.LogoWidth, buffer.ToString(), CultureInfo.CurrentCulture.Name);
        Console.Out.Write(line);
        Console.Out.Flush();
        Widget.Show();
    }
}
"""

CASES = [("net8.0", 8), ("net10.0", 10)]
CASE_IDS = [case[0] for case in CASES]


def _plain(lines):
    return [[(span.text, tuple(span.rgb), span.ansi256) for span in line] for line in lines]


def _installed_sdks(dotnet: str) -> dict[int, str]:
    result = subprocess.run(
        [dotnet, "--list-sdks"], capture_output=True, text=True, timeout=30, check=False
    )
    assert result.returncode == 0, f"dotnet --list-sdks failed:\n{result.stdout}\n{result.stderr}"
    found: dict[int, list[str]] = {}
    for line in result.stdout.splitlines():
        fields = line.split()
        if fields and fields[0].split(".")[0].isdigit():
            major = int(fields[0].split(".")[0])
            found.setdefault(major, []).append(fields[0])
    newest = {}
    for major, versions in found.items():
        newest[major] = max(versions, key=lambda v: [int(p) for p in v.split("-")[0].split(".")])
    return newest


def _write_csproj(
    root: Path,
    name: str,
    *,
    tfm: str,
    lang_version: str,
    implicit_usings: bool,
    output_type: str | None = "Exe",
    extra: dict[str, str] | None = None,
    references: dict[str, str] | None = None,
) -> None:
    properties = {
        "TargetFramework": tfm,
        "LangVersion": lang_version,
        **STRICT_PROPERTIES,
        "ImplicitUsings": "enable" if implicit_usings else "disable",
    }
    if output_type is not None:
        properties["OutputType"] = output_type
    properties.update(extra or {})
    rows = "".join(f"    <{key}>{value}</{key}>\n" for key, value in properties.items())
    items = ""
    if references:
        lines = "".join(
            f'    <ProjectReference Include="{path}" />\n' for path in references.values()
        )
        items = f"  <ItemGroup>\n{lines}  </ItemGroup>\n"
    project_dir = root / name
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / f"{name}.csproj").write_text(
        '<Project Sdk="Microsoft.NET.Sdk">\n'
        f"  <PropertyGroup>\n{rows}  </PropertyGroup>\n"
        f"{items}</Project>\n",
        encoding="utf-8",
    )


def _write_solution(root: Path, names: list[str]) -> Path:
    type_guid = "{9A19103F-16F7-4668-BE54-9A1E7A4F7556}"
    project_guids = {
        name: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, name)).upper() + "}" for name in names
    }
    lines = [
        "Microsoft Visual Studio Solution File, Format Version 12.00",
        "# Visual Studio Version 17",
        "VisualStudioVersion = 17.0.31903.59",
        "MinimumVisualStudioVersion = 10.0.40219.1",
    ]
    for name in names:
        lines += [
            f'Project("{type_guid}") = "{name}", "{name}\\{name}.csproj", "{project_guids[name]}"',
            "EndProject",
        ]
    lines += [
        "Global",
        "\tGlobalSection(SolutionConfigurationPlatforms) = preSolution",
        "\t\tDebug|Any CPU = Debug|Any CPU",
        "\t\tRelease|Any CPU = Release|Any CPU",
        "\tEndGlobalSection",
        "\tGlobalSection(ProjectConfigurationPlatforms) = postSolution",
    ]
    for guid in project_guids.values():
        for config in ("Debug", "Release"):
            lines.append(f"\t\t{guid}.{config}|Any CPU.ActiveCfg = {config}|Any CPU")
            lines.append(f"\t\t{guid}.{config}|Any CPU.Build.0 = {config}|Any CPU")
    lines += ["\tEndGlobalSection", "EndGlobal", ""]
    solution = root / "Strict.sln"
    solution.write_text("\n".join(lines), encoding="utf-8")
    return solution


class SolutionApp:
    """Executables from the multi-project strict solution for one target framework."""

    def __init__(self, root: Path, dotnet: str, tfm: str):
        self.root = root
        self.dotnet = dotnet
        self.tfm = tfm

    def dll(self, name: str) -> Path:
        return self.root / name / "bin" / "Release" / self.tfm / f"{name}.dll"

    def run(
        self,
        name: str,
        *,
        env: dict[str, str] | None = None,
        terminal: bool = True,
        cwd: Path | None = None,
    ):
        code, out, err = run_program(
            [self.dotnet, str(self.dll(name))],
            cwd or self.root,
            env or {},
            terminal=terminal,
        )
        return code, strip_startup(out) if terminal else out, err


pytestmark = pytest.mark.toolchain


@pytest.fixture(scope="module")
def sdks() -> tuple[str, dict[int, str]]:
    dotnet = require_tool("dotnet")
    return dotnet, _installed_sdks(dotnet)


@pytest.fixture(scope="module", params=CASES, ids=CASE_IDS)
def batch_project(tmp_path_factory, request, sdks):
    """One CSharpProject holding ejected hard fonts and HARD_LINES, built with all analyzers."""
    _, installed = sdks
    tfm, major = request.param
    if major not in installed:
        pytest.skip(f".NET SDK {major} is not installed")
    root = tmp_path_factory.mktemp(f"csharp-batch-{tfm}")
    project = CSharpProject(
        root,
        target_framework=tfm,
        implicit_usings=False,
        sdk_version=installed[major],
        extra_properties={
            "GenerateDocumentationFile": "true",
            "EnableTrimAnalyzer": "true",
            "EnableAOTAnalyzer": "true",
            "EnableSingleFileAnalyzer": "true",
        },
    )
    expected = {}
    project.add_eject("default")
    expected["default"] = expected_lines(font=FONT)
    for font in HARD_FONTS:
        project.add_eject(font, font=font, mode="zones")
        expected[font] = expected_lines(font=font, mode="zones")
    project.add_spans("hard_lines", HARD_LINES, mode="noise")
    expected["hard_lines"] = HARD_LINES
    app = project.build()
    return app, expected


@pytest.fixture(scope="module", params=CASES, ids=CASE_IDS)
def strict_solution(tmp_path_factory, request, sdks) -> SolutionApp:
    """Six global-namespace projects built once by `dotnet build` on a single solution."""
    dotnet, installed = sdks
    tfm, major = request.param
    if major not in installed:
        pytest.skip(f".NET SDK {major} is not installed")
    root = tmp_path_factory.mktemp(f"csharp-sln-{tfm}")
    (root / "global.json").write_text(
        f'{{"sdk": {{"version": "{installed[major]}"}}}}\n', encoding="utf-8"
    )

    sources: dict[str, Path] = {}
    fonts = {"DataOnly": FONT, "PrintOnly": "slant", "Both": "ansi_shadow", "SpanInterop": FONT}
    for name, font in fonts.items():
        export_dir = root / "_exports" / name
        result = eject("csharp", export_dir / "Logo.cs", font=font)
        assert result.exit_code == 0, result.output
        module_file = export_dir / "Logo.cs"
        project_dir = root / name
        project_dir.mkdir(parents=True)
        shutil.copyfile(module_file, project_dir / "Logo.cs")
        sources[name] = module_file

    hard_module = csharp_scaffold.build_module(HARD_LINES, mode="noise", colors=[])
    hard_dir = root / "HardSpans"
    hard_dir.mkdir(parents=True)
    (hard_dir / "Logo.cs").write_text(hard_module, encoding="utf-8")

    _write_csproj(
        root,
        "DataOnly",
        tfm=tfm,
        lang_version="9.0",
        implicit_usings=False,
        extra={"InvariantGlobalization": "true"},
    )
    _write_csproj(
        root,
        "HardSpans",
        tfm=tfm,
        lang_version="9.0",
        implicit_usings=False,
        extra={"InvariantGlobalization": "true"},
    )
    (root / "DataOnly" / "Program.cs").write_text(DATA_DUMP_PROGRAM, encoding="utf-8")
    (root / "HardSpans" / "Program.cs").write_text(DATA_DUMP_PROGRAM, encoding="utf-8")

    _write_csproj(root, "PrintOnly", tfm=tfm, lang_version="9.0", implicit_usings=False)
    (root / "PrintOnly" / "Program.cs").write_text(PRINT_ONLY_PROGRAM, encoding="utf-8")

    _write_csproj(root, "Both", tfm=tfm, lang_version="10.0", implicit_usings=True)
    (root / "Both" / "Program.cs").write_text(BOTH_PROGRAM, encoding="utf-8")

    _write_csproj(root, "SpanInterop", tfm=tfm, lang_version="10.0", implicit_usings=True)
    (root / "SpanInterop" / "Program.cs").write_text(SPAN_INTEROP_PROGRAM, encoding="utf-8")

    _write_csproj(
        root,
        "Branding",
        tfm=tfm,
        lang_version="10.0",
        implicit_usings=True,
        output_type="Library",
        extra={"IsTrimmable": "true"},
    )
    shutil.copyfile(sources["DataOnly"], root / "Branding" / "Logo.cs")
    (root / "Branding" / "Widget.cs").write_text(WIDGET_SOURCE, encoding="utf-8")

    _write_csproj(
        root,
        "Consumer",
        tfm=tfm,
        lang_version="9.0",
        implicit_usings=False,
        extra={"InvariantGlobalization": "true"},
        references={"Branding": "../Branding/Branding.csproj"},
    )
    (root / "Consumer" / "Program.cs").write_text(CONSUMER_PROGRAM, encoding="utf-8")

    names = ["DataOnly", "HardSpans", "PrintOnly", "Both", "SpanInterop", "Branding", "Consumer"]
    solution = _write_solution(root, names)
    env = {
        **os.environ,
        "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        "DOTNET_NOLOGO": "1",
        "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1",
        "DOTNET_CLI_UI_LANGUAGE": "en",
        "MSBUILDDISABLENODEREUSE": "1",
    }
    result = subprocess.run(
        [dotnet, "build", str(solution), "-c", "Release", "--nologo", "--ignore-failed-sources"],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, f"dotnet build failed:\n{result.stdout}\n{result.stderr}"
    diagnostics = result.stdout + result.stderr
    assert not re.search(r": warning [A-Z]+\d+", diagnostics), diagnostics
    app = SolutionApp(root, dotnet, tfm)
    for name in names:
        assert app.dll(name).is_file()
        assert (root / name / "bin" / "Release" / tfm / f"{name}.xml").is_file()
    for name, source_file in sources.items():
        assert (root / name / "Logo.cs").read_bytes() == source_file.read_bytes()
    return app


def test_batch_modules_data_and_print(batch_project):
    app, expected = batch_project
    for name, lines in expected.items():
        code, out, err = app.run(f"data:{name}", terminal=False)
        assert (code, err) == (0, b"")
        parsed = parse_data(out)
        assert parsed["lines"] == _plain(lines)
        assert parsed["width"] == spans.width(lines)

    print_env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    for name in ("default", "hard_lines", *HARD_FONTS[:2]):
        code, out, err = app.run(name, env=print_env, terminal=True)
        assert (code, out, err) == (0, expected_output(expected[name], "truecolor"), b"")


def test_data_only_uses_lines_and_width_invariant_culture(strict_solution, tmp_path):
    code, out, err = strict_solution.run(
        "DataOnly",
        env={"LANG": "es_ES.UTF-8", "TERM": "xterm-256color"},
        terminal=False,
        cwd=tmp_path,
    )
    assert (code, err) == (0, b"culture=[]\n")
    parsed = parse_data(out)
    lines = expected_lines()
    assert parsed["lines"] == _plain(lines)
    assert parsed["width"] == spans.width(lines)


def test_hard_lines_module_keeps_special_text_and_width(strict_solution, tmp_path):
    code, out, err = strict_solution.run("HardSpans", terminal=False, cwd=tmp_path)
    assert (code, err) == (0, b"culture=[]\n")
    parsed = parse_data(out)
    assert parsed["lines"] == _plain(HARD_LINES)
    assert parsed["width"] == spans.width(HARD_LINES)


@pytest.mark.parametrize(("env", "depth"), TERMINALS)
def test_print_only_program_follows_terminal_rules(strict_solution, tmp_path, env, depth):
    actual = strict_solution.run("PrintOnly", env=env, terminal=True, cwd=tmp_path)
    assert actual == (0, expected_output(expected_lines(font="slant"), depth), b"")


def test_print_only_is_silent_when_redirected(strict_solution, tmp_path):
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    assert strict_solution.run("PrintOnly", env=env, terminal=False, cwd=tmp_path) == (0, b"", b"")


def test_class_library_has_documented_public_api_and_internal_logo(strict_solution):
    root = strict_solution.root
    docs = (root / "Branding" / "bin" / "Release" / strict_solution.tfm / "Branding.xml").read_text(
        encoding="utf-8"
    )
    for member in (
        "T:Acme.Branding.Widget",
        "M:Acme.Branding.Widget.#ctor(System.String)",
        "P:Acme.Branding.Widget.LogoWidth",
        "M:Acme.Branding.Widget.Describe",
        "M:Acme.Branding.Widget.Show",
    ):
        assert f'"{member}"' in docs
    logo_source = (root / "Branding" / "Logo.cs").read_text(encoding="utf-8")
    assert "internal static class Logo" in logo_source


def test_program_using_both_print_and_data(strict_solution, tmp_path):
    lines = expected_lines(font="ansi_shadow")
    total = sum(1 + s.rgb[0] + s.rgb[1] + s.rgb[2] + s.ansi256 for line in lines for s in line)
    summary = f"{spans.width(lines)}:{total}\n".encode("ascii")
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    code, out, err = strict_solution.run("Both", env=env, terminal=True, cwd=tmp_path)
    assert (code, out, err) == (0, expected_output(lines, "truecolor"), summary)

    code, out, err = strict_solution.run(
        "Both", env={"NO_COLOR": "1", **env}, terminal=False, cwd=tmp_path
    )
    assert (code, out, err) == (0, b"", summary)


def test_program_using_system_span_char_alongside_logo_span(strict_solution, tmp_path):
    lines = expected_lines()
    prefix = "z" * (spans.width(lines) % 31 + 1) + "\n"
    utf16_chars = sum(len(s.text.encode("utf-16-le")) // 2 for line in lines for s in line)
    code, out, err = strict_solution.run(
        "SpanInterop",
        env={"TERM": "xterm-256color", "COLORTERM": "other"},
        terminal=True,
        cwd=tmp_path,
    )
    assert (code, out, err) == (
        0,
        prefix.encode("ascii") + expected_output(lines, "256"),
        f"{utf16_chars}\n".encode("ascii"),
    )


def test_consumer_of_class_library_with_public_api_and_span_char(strict_solution, tmp_path):
    lines = expected_lines()
    width = spans.width(lines)
    expected_line = f"brand:{width}:{len(lines)}|{width}|widget|\n".encode("ascii")
    env = {"LANG": "es_ES.UTF-8", "TERM": "xterm-256color", "COLORTERM": "truecolor"}

    code, out, err = strict_solution.run("Consumer", env=env, terminal=False, cwd=tmp_path)
    assert (code, out, err) == (0, expected_line, b"")

    code, out, err = strict_solution.run("Consumer", env=env, terminal=True, cwd=tmp_path)
    assert (code, out, err) == (0, expected_line + expected_output(lines, "truecolor"), b"")
