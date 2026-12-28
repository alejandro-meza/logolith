"""Analyzer and integration checks for the PowerShell script (`logo.ps1`).

Every snippet runs through `PowerShellProject.run_script` or the shared runner, and
`run_script` starts it with `Set-StrictMode -Version Latest` and
`$ErrorActionPreference = 'Stop'`. Tests that need `pwsh` carry the `toolchain` mark.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from native_export import (
    FONT,
    HARD_FONTS,
    HARD_LINES,
    expected_lines,
    expected_output,
    require_tool,
    run_program,
)
from powershell_tools import (
    END_MARKER,
    START_MARKER,
    PowerShellProject,
    extract_between,
    extract_output,
)

from logolith.spans import width

pytestmark = pytest.mark.toolchain

TERMINAL_ENV = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}


def _ps_quote(text: str | Path) -> str:
    return "'" + str(text).replace("'", "''") + "'"


def _ps_list(paths) -> str:
    return "@(" + ", ".join(_ps_quote(path) for path in paths) + ")"


def _invoke_json(project: PowerShellProject, body: str, env: dict[str, str] | None = None) -> dict:
    """Run `body` (which sets `$result`) on a pipe and return its JSON value.

    Also requires that nothing else reached standard output around the JSON.
    """
    script = (
        f"{body}\n"
        f"[Console]::Out.Write('{START_MARKER}')\n"
        f"[Console]::Out.Write((ConvertTo-Json -InputObject $result -Depth 8 -Compress))\n"
        f"[Console]::Out.Write('{END_MARKER}')\n"
        f"[Console]::Out.Flush()\n"
    )
    code, out, err = project.run_script(script, env, terminal=False)
    assert code == 0, f"PowerShell failed ({code}): {err.decode(errors='replace')}"
    payload = extract_between(out)
    framed = START_MARKER.encode() + payload + END_MARKER.encode()
    assert out == framed, f"unexpected output around result: {out!r}"
    return json.loads(payload.decode("utf-8"))


@pytest.fixture(scope="module")
def project(tmp_path_factory) -> PowerShellProject:
    root = tmp_path_factory.mktemp("powershell-scripts")
    proj = PowerShellProject(root)
    proj.add_eject("default")
    for font in HARD_FONTS:
        proj.add_eject(font, font=font)
    proj.add_spans("hard", HARD_LINES)
    return proj.build()


@pytest.fixture(scope="module")
def psanalyzer(project: PowerShellProject) -> dict[str, str]:
    """Environment carrying PSModulePath, or skip when PSScriptAnalyzer is missing."""
    require_tool("pwsh")
    env = {}
    # PowerShell's module path variable is spelled PSModulePath, also on Linux.
    ps_module_path = os.environ.get("PSModulePath")  # noqa: SIM112
    if ps_module_path:
        env["PSModulePath"] = ps_module_path
    code, out, _ = project.run_script(
        "(Get-Module -ListAvailable -Name PSScriptAnalyzer | Select-Object -First 1).Version",
        env,
        strict=False,
    )
    if code != 0 or not out.strip():
        missing = pytest.fail if os.environ.get("LOGOLITH_REQUIRE_TOOLCHAINS") else pytest.skip
        missing("PSScriptAnalyzer is not installed")
    code, _, err = project.run_script("Import-Module PSScriptAnalyzer -ErrorAction Stop", env)
    assert code == 0, f"PSScriptAnalyzer failed to import: {err.decode(errors='replace')}"
    return env


def test_script_analyzer_reports_no_findings(
    project: PowerShellProject, psanalyzer: dict[str, str]
):
    paths = [project.modules["default"], project.modules["hard"]]
    paths += [project.modules[font] for font in HARD_FONTS]
    result = _invoke_json(
        project,
        f"""
Import-Module PSScriptAnalyzer -ErrorAction Stop
$syntaxSettings = @{{
    Rules = @{{
        PSUseCompatibleSyntax = @{{
            Enable = $true
            TargetVersions = @('5.1', '7.4')
        }}
    }}
}}
$findings = @()
foreach ($path in {_ps_list(paths)}) {{
    $findings += @(Invoke-ScriptAnalyzer -Path $path)
    $findings += @(Invoke-ScriptAnalyzer -Path $path -Settings $syntaxSettings)
}}
$result = @($findings | ForEach-Object {{ "$($_.ScriptName):$($_.Line) $($_.RuleName): $($_.Message)" }})
""",
        psanalyzer,
    )
    assert result == [], "Script Analyzer findings:\n" + "\n".join(result)


def test_dot_sourcing_leaves_two_functions_no_variables_and_no_output(project: PowerShellProject):
    for terminal in (False, True):
        code, out, err = project.run(
            "default", TERMINAL_ENV, terminal=terminal, action="dot_source"
        )
        assert code == 0, err.decode(errors="replace")
        info = json.loads(out.decode("utf-8"))
        assert info == {
            "OutputCount": 0,
            "AddedVariables": [],
            "HasGetLogo": True,
            "HasShowLogo": True,
        }
        if terminal:
            assert err == b""

    path = project.modules["default"]
    result = _invoke_json(
        project,
        f"""
$beforeVars = @(Get-Variable | ForEach-Object Name)
$beforeFuncs = @(Get-ChildItem -Path Function: | ForEach-Object Name)
. {_ps_quote(path)}
$afterVars = @(Get-Variable | ForEach-Object Name)
$afterFuncs = @(Get-ChildItem -Path Function: | ForEach-Object Name)
$newFuncs = @($afterFuncs | Where-Object {{ $beforeFuncs -notcontains $_ }} | Sort-Object)
$removedFuncs = @($beforeFuncs | Where-Object {{ $afterFuncs -notcontains $_ }})
$scratch = @('beforeVars', 'afterVars', 'beforeFuncs', 'afterFuncs', 'newFuncs',
    'removedFuncs', 'newVars', 'scratch', '_', 'PSItem')
$newVars = @($afterVars | Where-Object {{
    $scratch -notcontains $_ -and $beforeVars -notcontains $_
}})
$result = [ordered]@{{
    NewFunctions = @($newFuncs)
    RemovedFunctions = @($removedFuncs)
    NewVariables = @($newVars)
}}
""",
    )
    assert result == {
        "NewFunctions": ["Get-Logo", "Show-Logo"],
        "RemovedFunctions": [],
        "NewVariables": [],
    }


def test_load_from_another_directory(project: PowerShellProject):
    script_dir = project.modules["default"].parent
    assert not (script_dir / "logo.txt").exists()

    other_dir = project.root / "caller" / "nested"
    other_dir.mkdir(parents=True)
    rel = os.path.relpath(script_dir / "logo.ps1", other_dir).replace(os.sep, "/")

    # Run a script living in another directory, whose working directory is `other_dir`.
    snippet = f"""
Set-Location -LiteralPath {_ps_quote(other_dir)}
. '{rel}'
$logo = Get-Logo
[Console]::Out.Write('{START_MARKER}')
[Console]::Out.Write(($logo | ConvertTo-Json -Depth 6 -Compress))
[Console]::Out.Write('{END_MARKER}')
[Console]::Out.Flush()
"""
    caller_script = other_dir / "caller_check.ps1"
    caller_script.write_text(snippet, encoding="utf-8-sig", newline="\n")
    code, out, err = run_program(
        [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(caller_script)],
        other_dir,
        {},
        terminal=False,
    )
    assert code == 0, err.decode(errors="replace")
    data = json.loads(extract_between(out).decode("utf-8"))
    expected = expected_lines(FONT)
    assert data["Width"] == width(expected)
    got_text = ["".join(span["Text"] for span in line) for line in data["Lines"]]
    assert got_text == ["".join(span.text for span in line) for line in expected]

    # Dot-source through a relative path after Set-Location, on a terminal.
    code, out, err = project.run_script(
        f"""
Set-Location -LiteralPath {_ps_quote(other_dir)}
. '{rel}'
$captured = Show-Logo
if (@($captured).Count -ne 0) {{ throw 'Show-Logo returned pipeline output' }}
""",
        TERMINAL_ENV,
        terminal=True,
    )
    assert code == 0, err.decode(errors="replace")
    cleaned = out.replace(b"\x1b[39;49m", b"")
    assert expected_output(expected, "truecolor") in cleaned


def test_imported_as_module_with_import_module(project: PowerShellProject):
    path = project.modules["default"]
    other_dir = project.root / "module-caller"
    other_dir.mkdir(exist_ok=True)
    result = _invoke_json(
        project,
        f"""
Set-Location -LiteralPath {_ps_quote(other_dir)}
$imported = @(Import-Module -Name {_ps_quote(path)} -ErrorAction Stop)
if ($imported.Count -ne 0) {{ throw 'Import-Module wrote to the pipeline' }}
$cmds = @(Get-Command -Name Get-Logo, Show-Logo -ErrorAction Stop | ForEach-Object Name | Sort-Object)
$captured = Show-Logo
$logo = Get-Logo
# Re-import by relative path from the module's own directory.
Set-Location -LiteralPath {_ps_quote(path.parent)}
Import-Module ./logo.ps1 -Force -ErrorAction Stop
$logoAgain = Get-Logo
$result = [ordered]@{{
    Commands = $cmds
    Captured = @($captured).Count
    Width = $logo.Width
    AgainWidth = $logoAgain.Width
    LineCount = $logo.Lines.Count
    FirstLine = (@($logo.Lines[0] | ForEach-Object Text) -join '')
}}
""",
    )
    expected = expected_lines(FONT)
    assert result["Commands"] == ["Get-Logo", "Show-Logo"]
    assert result["Captured"] == 0
    assert result["Width"] == width(expected)
    assert result["AgainWidth"] == width(expected)
    assert result["LineCount"] == len(expected)
    assert result["FirstLine"] == "".join(span.text for span in expected[0])


def test_captured_output_stays_empty(project: PowerShellProject):
    # Redirected output: nothing is printed and $salida stays $null / empty.
    code, out, err = project.run("default", TERMINAL_ENV, terminal=False, action="capture")
    assert code == 0 and out == b"0"

    script = project.root / "capture_only.ps1"
    path = project.modules["default"]
    script.write_text(
        f". {_ps_quote(path)}\n$salida = Show-Logo\n$salida2 = Show-Logo\n",
        encoding="utf-8-sig",
        newline="\n",
    )
    code, out, err = run_program(
        [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)],
        project.root,
        TERMINAL_ENV,
        terminal=False,
    )
    assert (code, out, err) == (0, b"", b"")

    # On a terminal the logo is printed, but still never enters $salida.
    code, out, err = project.run_script(
        f"""
. {_ps_quote(path)}
$salida = Show-Logo
$salida2 = Show-Logo
[Console]::Out.Write('{START_MARKER}')
[Console]::Out.Write(('null=' + ($null -eq $salida) + ';count=' + @($salida).Count + ',' + @($salida2).Count))
[Console]::Out.Write('{END_MARKER}')
[Console]::Out.Flush()
""",
        TERMINAL_ENV,
        terminal=True,
    )
    assert code == 0, err.decode(errors="replace")
    assert extract_between(out) == b"null=True;count=0,0"
    before_marker = out.split(START_MARKER.encode(), 1)[0].replace(b"\x1b[39;49m", b"")
    assert expected_output(expected_lines(FONT), "truecolor") in before_marker


def test_show_logo_and_get_logo_called_twice(project: PowerShellProject):
    path = project.modules["default"]
    env = {"TERM": "xterm-256color"}
    code, out, err = project.run_script(
        f"""
. {_ps_quote(path)}
$before = "$($PSStyle.OutputRendering)"
$start = '{START_MARKER}'
$end = '{END_MARKER}'
[Console]::Out.Write($start); [Console]::Out.Flush()
Show-Logo
Show-Logo
[Console]::Out.Write($end); [Console]::Out.Flush()
$after = "$($PSStyle.OutputRendering)"
if ($before -cne $after) {{ throw "OutputRendering changed: $before -> $after" }}
""",
        env,
        terminal=True,
    )
    assert code == 0, err.decode(errors="replace")
    expected_bytes = expected_output(expected_lines(FONT, mode="diagonal"), "256")
    assert extract_output(out) == expected_bytes * 2

    result = _invoke_json(
        project,
        f"""
. {_ps_quote(path)}
$g1 = Get-Logo
$g2 = Get-Logo
$result = [ordered]@{{
    Equal = ((ConvertTo-Json $g1 -Depth 6 -Compress) -ceq (ConvertTo-Json $g2 -Depth 6 -Compress))
    Width = $g1.Width
}}
""",
    )
    assert result == {"Equal": True, "Width": width(expected_lines(FONT))}


def test_get_help_show_logo(project: PowerShellProject):
    path = project.modules["default"]
    result = _invoke_json(
        project,
        f"""
. {_ps_quote(path)}
$h = Get-Help Show-Logo -ErrorAction Stop
$examples = Get-Help Show-Logo -Examples -ErrorAction Stop
$hg = Get-Help Get-Logo -ErrorAction Stop
$exampleText = ($examples | Out-String)
$result = [ordered]@{{
    Name = $h.Name
    Synopsis = $h.Synopsis.Trim()
    HasExample = ($exampleText -match 'Show-Logo')
    GetSynopsis = $hg.Synopsis.Trim()
}}
""",
    )
    assert result["Name"] == "Show-Logo"
    assert "Prints the logo" in result["Synopsis"]
    assert result["HasExample"] is True
    assert "Returns the logo" in result["GetSynopsis"]


def test_powershell_parser_reports_no_errors_on_hard_lines(project: PowerShellProject):
    hard = project.modules["hard"]
    parse_paths = [project.modules["default"], hard, *(project.modules[f] for f in HARD_FONTS)]
    result = _invoke_json(
        project,
        f"""
$allErrors = @()
$tokenTotal = 0
foreach ($path in {_ps_list(parse_paths)}) {{
    $tokens = $null
    $errors = $null
    $null = [System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$errors)
    $allErrors += @($errors | ForEach-Object {{ "$path : $($_.Message)" }})
    $tokenTotal += @($tokens).Count
}}
$text = [System.IO.File]::ReadAllText({_ps_quote(hard)})
$tokens2 = $null
$errors2 = $null
$null = [System.Management.Automation.Language.Parser]::ParseInput($text, [ref]$tokens2, [ref]$errors2)
$allErrors += @($errors2 | ForEach-Object {{ "ParseInput: $($_.Message)" }})
$result = [ordered]@{{
    Errors = @($allErrors)
    Tokens = $tokenTotal
}}
""",
    )
    assert result["Errors"] == []
    assert result["Tokens"] > 0

    data = project.data("hard")
    assert data["Width"] == width(HARD_LINES)
    assert len(data["Lines"]) == len(HARD_LINES)
    assert data["Lines"][5] == []
    for got_line, expected_line in zip(data["Lines"], HARD_LINES, strict=True):
        assert len(got_line) == len(expected_line)
        for got_span, expected_span in zip(got_line, expected_line, strict=True):
            assert got_span["Text"] == expected_span.text
            assert got_span["Rgb"] == list(expected_span.rgb)
            assert got_span["Ansi256"] == expected_span.ansi256


def test_windows_powershell_51_bom_and_syntax_compatibility(
    project: PowerShellProject, psanalyzer: dict[str, str]
):
    raw = project.modules["default"].read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf#")
    assert "\ufeff" not in raw.decode("utf-8-sig")

    # Block characters are stored as literal UTF-8 right after the BOM, not ANSI bytes.
    block_raw = project.modules["ansi_shadow"].read_bytes()
    assert block_raw.startswith(b"\xef\xbb\xbf#")
    block_text = block_raw.decode("utf-8-sig")
    assert "\u2588" in block_text
    assert "\u2588".encode() in block_raw

    # Both 5.1 and 7.4 minimum versions checked one at a time.
    result = _invoke_json(
        project,
        f"""
Import-Module PSScriptAnalyzer -ErrorAction Stop
$findings = @()
foreach ($version in @('5.1', '7.4')) {{
    $settings = @{{
        Rules = @{{
            PSUseCompatibleSyntax = @{{
                Enable = $true
                TargetVersions = @($version)
            }}
        }}
    }}
    foreach ($path in {_ps_list([project.modules["default"], project.modules["hard"]])}) {{
        $findings += @(Invoke-ScriptAnalyzer -Path $path -Settings $settings)
    }}
}}
$result = @($findings | ForEach-Object {{ "$($_.RuleName) [$($_.Line)]: $($_.Message)" }})
""",
        psanalyzer,
    )
    assert result == [], f"PSUseCompatibleSyntax findings: {result}"

    # Loading with StrictMode Latest and calling both functions succeeds (run_script default).
    result = _invoke_json(
        project,
        f"""
. {_ps_quote(project.modules["default"])}
$logo = Get-Logo
$captured = Show-Logo
$result = [ordered]@{{
    Width = $logo.Width
    Captured = @($captured).Count
}}
""",
        TERMINAL_ENV,
    )
    assert result == {"Width": width(expected_lines(FONT)), "Captured": 0}
