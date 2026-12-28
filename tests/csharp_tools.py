"""Compile and run the C# module of `eject --format csharp` (and `build_module`).

Typical use in a toolchain test:

    project = CSharpProject(tmp_path_factory.mktemp("csharp"))
    project.add_eject("default")
    project.add_spans("hard", HARD_LINES)
    app = project.build()

    app.run("default", env={"TERM": "xterm-256color"}, terminal=True)
    code, out, err = app.run("data:default", terminal=False)  # Width and base64 spans on stdout

`parse_data(out)` turns the `data:<name>` output back into
`{"width": int, "lines": [[(text, (r, g, b), ansi256), ...], ...]}`.

Many modules live in one project, each under its own namespace, so a batch compiles
with a single `dotnet build`. NuGet restore runs on the first build of each project
under an inter-process lock; later builds of the same project pass `--no-restore`.

For custom programs pass `program=` to `build` (a full `Program.cs` that calls
`<namespace>.Logo` for namespaces in `app.namespaces` or `project.namespaces`) and add
extra types such as a `System.Span<T>` collision with `add_file`. Settings such as
`target_framework`, `lang_version`, `implicit_usings` and `sdk_version` are options of
`CSharpProject`. `app.run` uses `native_export.run_program` with a clean environment
and invokes the built DLL through the `dotnet` muxer so the matching runtime is found.
"""

from __future__ import annotations

import base64
import fcntl
import os
import re
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path

from native_export import COLORS, FONT, require_tool, run_program
from typer.testing import CliRunner

from logolith import csharp_scaffold, spans
from logolith.cli import app as cli_app

#: Sequences that .NET writes to a terminal when `Console` is first used (terminfo `smkx`).
STARTUP_PREFIXES = (b"\x1b[?1h\x1b=", b"\x1b[?1h", b"\x1b=")

NULLABLE_DIRECTIVE = "#nullable enable\n"


def strip_startup(data: bytes) -> bytes:
    """Remove only .NET's leading terminal startup sequences, never logo bytes."""
    changed = True
    while changed:
        changed = False
        for prefix in STARTUP_PREFIXES:
            if data.startswith(prefix):
                data = data[len(prefix) :]
                changed = True
    return data


def parse_data(out: bytes) -> dict:
    """Parse the output of the default program's `data:<name>` command."""
    lines = out.decode("ascii").split("\n")
    if not lines or not lines[0].startswith("W ") or lines[-1] != "":
        raise ValueError(f"Malformed data output: {out!r}")
    width = int(lines[0][2:])
    result_lines = []
    for row in lines[1:-1]:
        spans_in_line = []
        for item in row.split(" ") if row else []:
            r, g, b, ansi256, encoded = item.split(",")
            text = base64.b64decode(encoded.encode("ascii")).decode("utf-8")
            spans_in_line.append((text, (int(r), int(g), int(b)), int(ansi256)))
        result_lines.append(spans_in_line)
    return {"width": width, "lines": result_lines}


def _namespace_for(name: str) -> str:
    return "Logo_" + re.sub(r"[^0-9a-zA-Z_]", "_", name)


def _quote_csharp(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


class CSharpApp:
    """A built C# project that can be run repeatedly."""

    def __init__(self, root: Path, dotnet: str, dll: Path, namespaces: dict[str, str]):
        self.root = root
        self.dotnet = dotnet
        self.dll = dll
        self.namespaces = namespaces

    def command(self, *args: str) -> list[str]:
        """Command line for `native_export.run_program` or `subprocess`."""
        return [self.dotnet, str(self.dll), *args]

    def run(
        self,
        *args: str,
        env: dict[str, str] | None = None,
        terminal: bool = True,
        cwd: Path | None = None,
        strip: bool = True,
    ):
        """Run with `(code, stdout, stderr)`; strip .NET's startup bytes unless `strip=False`."""
        code, out, err = run_program(
            self.command(*args), cwd or self.root, env or {}, terminal=terminal
        )
        return code, strip_startup(out) if strip else out, err


class CSharpProject:
    """A .NET project that compiles many generated `Logo` classes, one per namespace."""

    def __init__(
        self,
        root: Path,
        *,
        target_framework: str = "net8.0",
        lang_version: str | None = None,
        implicit_usings: bool = False,
        assembly_name: str = "LogoTestApp",
        sdk_version: str | None = None,
        extra_properties: dict[str, str] | None = None,
    ):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.target_framework = target_framework
        self.lang_version = lang_version or ("10.0" if implicit_usings else "9.0")
        self.implicit_usings = implicit_usings
        self.assembly_name = assembly_name
        self.extra_properties = dict(extra_properties or {})
        self.namespaces: dict[str, str] = {}
        self._sources: dict[str, str] = {}
        self._restored = False
        if sdk_version:
            (self.root / "global.json").write_text(
                f'{{"sdk": {{"version": "{sdk_version}"}}}}\n', encoding="utf-8"
            )

    def add_module(self, name: str, source: str) -> str:
        """Add a complete `Logo.cs` source to a fresh namespace; return the namespace."""
        namespace = _namespace_for(name)
        if namespace in self._sources:
            raise ValueError(f"Module already added: {name}")
        if NULLABLE_DIRECTIVE not in source:
            raise ValueError("Expected `#nullable enable` in a generated C# module")
        head, body = source.split(NULLABLE_DIRECTIVE, 1)
        wrapped = f"{head}{NULLABLE_DIRECTIVE}\nnamespace {namespace}\n{{\n{body.rstrip()}\n}}\n"
        self.namespaces[name] = namespace
        self._sources[namespace] = wrapped
        return namespace

    def add_spans(
        self,
        name: str,
        lines: list[list[spans.Span]],
        *,
        mode: str = "diagonal",
        colors: Sequence[str] = COLORS,
    ) -> str:
        """Build a module from arbitrary spans with `build_module` and add it."""
        source = csharp_scaffold.build_module(lines, mode=mode, colors=list(colors))
        return self.add_module(name, source)

    def add_eject(
        self,
        name: str = "default",
        *extra: str,
        font: str = FONT,
        mode: str = "diagonal",
        colors: Sequence[str] = COLORS,
        wordmark: str = "demo",
        seed: int = 0,
    ) -> str:
        """Run `eject demo --format csharp ...` and add the file it writes."""
        with tempfile.TemporaryDirectory(prefix="logolith-cs-") as tmp:
            output = Path(tmp) / "Logo.cs"
            args = [
                "eject",
                wordmark,
                "--format",
                "csharp",
                "--colors",
                ",".join(colors),
                "--font",
                font,
                "--mode",
                mode,
                "-o",
                str(output),
            ]
            if mode == "noise":
                args += ["--seed", str(seed)]
            result = CliRunner().invoke(cli_app, [*args, *extra])
            if result.exit_code != 0:
                raise AssertionError(f"eject failed: {result.output}")
            source = output.read_text(encoding="utf-8")
        return self.add_module(name, source)

    def add_file(self, relative_path: str, content: str) -> None:
        """Add an extra C# source file (or other project file) under the project root."""
        path = self.root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def build(self, program: str | None = None) -> CSharpApp:
        """Build once in Release mode with all analyzers and warnings as errors."""
        dotnet = require_tool("dotnet")
        if program is None:
            program = self._dispatcher_program()
        (self.root / f"{self.assembly_name}.csproj").write_text(self._csproj(), encoding="utf-8")
        (self.root / "Program.cs").write_text(program, encoding="utf-8")
        modules_dir = self.root / "Modules"
        modules_dir.mkdir(exist_ok=True)
        for namespace, source in self._sources.items():
            (modules_dir / f"{namespace}.cs").write_text(source, encoding="utf-8")

        env = {
            **os.environ,
            "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
            "DOTNET_NOLOGO": "1",
            "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1",
        }
        command = [dotnet, "build", "-c", "Release"]
        if self._restored:
            command.append("--no-restore")
        with open(Path(tempfile.gettempdir()) / "logolith-csharp-build.lock", "w") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            result = subprocess.run(
                command,
                cwd=self.root,
                env=env,
                capture_output=True,
                text=True,
                timeout=300,
            )
        self._restored = True
        if result.returncode != 0:
            raise AssertionError(f"dotnet build failed:\n{result.stdout}\n{result.stderr}")
        dll = self.root / "bin" / "Release" / self.target_framework / f"{self.assembly_name}.dll"
        return CSharpApp(self.root, dotnet, dll, dict(self.namespaces))

    def _csproj(self) -> str:
        properties = {
            "OutputType": "Exe",
            "TargetFramework": self.target_framework,
            "AssemblyName": self.assembly_name,
            "LangVersion": self.lang_version,
            "Nullable": "enable",
            "ImplicitUsings": "enable" if self.implicit_usings else "disable",
            "TreatWarningsAsErrors": "true",
            "AnalysisMode": "All",
            "EnforceCodeStyleInBuild": "true",
            "IsAotCompatible": "true",
            **self.extra_properties,
        }
        rows = "".join(f"    <{key}>{value}</{key}>\n" for key, value in properties.items())
        return (
            '<Project Sdk="Microsoft.NET.Sdk">\n'
            f"  <PropertyGroup>\n{rows}  </PropertyGroup>\n"
            "</Project>\n"
        )

    def _dispatcher_program(self) -> str:
        body = [
            "internal static class Program",
            "{",
            "    private static int Main(string[] args)",
            "    {",
            "        if (args.Length == 0) return 2;",
            "        switch (args[0])",
            "        {",
        ]
        dumps = []
        for index, (name, namespace) in enumerate(self.namespaces.items()):
            logo = f"{namespace}.Logo"
            method = f"Dump{index}"
            body += [
                f"            case {_quote_csharp(name)}:",
                f"                {logo}.Print();",
                "                return 0;",
                f"            case {_quote_csharp('data:' + name)}:",
                f"                {method}();",
                "                return 0;",
            ]
            dumps += [
                f"    private static void {method}()",
                "    {",
                f'        global::System.Console.Out.Write("W " + {logo}.Width + "\\n");',
                f"        foreach (var line in {logo}.Lines)",
                "        {",
                "            bool first = true;",
                "            foreach (var span in line)",
                "            {",
                '                if (!first) global::System.Console.Out.Write(" ");',
                "                first = false;",
                "                global::System.Console.Out.Write(",
                '                    span.R.ToString(global::System.Globalization.CultureInfo.InvariantCulture) + "," +',
                '                    span.G.ToString(global::System.Globalization.CultureInfo.InvariantCulture) + "," +',
                '                    span.B.ToString(global::System.Globalization.CultureInfo.InvariantCulture) + "," +',
                '                    span.Ansi256.ToString(global::System.Globalization.CultureInfo.InvariantCulture) + "," +',
                "                    global::System.Convert.ToBase64String(",
                "                        global::System.Text.Encoding.UTF8.GetBytes(span.Text)));",
                "            }",
                '            global::System.Console.Out.Write("\\n");',
                "        }",
                "        global::System.Console.Out.Flush();",
                "    }",
                "",
            ]
        body += ["            default: return 2;", "        }", "    }", "", *dumps, "}", ""]
        return "\n".join(body)
