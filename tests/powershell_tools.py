"""Shared helpers to export, load and run PowerShell logos with `pwsh`.

Build one `PowerShellProject` per test module (a module-scoped fixture), call
`build()` once, and run it many times: every run starts a fresh `pwsh` process that
only sees `PATH` and the environment passed to `run_program`.

`pwsh` writes its own sequences to a terminal around a script and around `Write-Host`.
`run` and `extract_output` slice out the bytes between two markers and drop the
`ESC[39;49m` wrappers `pwsh` emits around `Write-Host`, leaving the exact bytes that
`Show-Logo` wrote.
"""

from __future__ import annotations

import json
from pathlib import Path

from native_export import COLORS, FONT, eject, require_tool, run_program

from logolith import powershell_scaffold
from logolith.spans import Span

START_MARKER = "<<<logolith:begin>>>"
END_MARKER = "<<<logolith:end>>>"
_WRITE_HOST_RESET = b"\x1b[39;49m"


def extract_between(raw: bytes) -> bytes:
    """The bytes written between the helper's start and end markers."""
    start = START_MARKER.encode()
    end = END_MARKER.encode()
    begin = raw.find(start)
    finish = raw.rfind(end)
    if begin < 0 or finish < begin + len(start):
        raise AssertionError(f"markers missing from output: {raw!r}")
    return raw[begin + len(start) : finish]


def extract_output(raw: bytes) -> bytes:
    """Logo bytes from a terminal run, without pwsh's startup and Write-Host sequences."""
    return extract_between(raw).replace(_WRITE_HOST_RESET, b"")


def _quote(text: str) -> str:
    """A single-quoted PowerShell string literal for paths and messages."""
    out = []
    for char in text:
        if char in "'\u2018\u2019\u201a\u201b":
            out.append(char * 2)
        else:
            out.append(char)
    return "'" + "".join(out) + "'"


RUNNER_TEMPLATE = r"""
param(
    [Parameter(Mandatory = $true)][string]$Action,
    [Parameter(Mandatory = $true)][string]$Name
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$modules = @{
@MODULES@
}
$path = $modules[$Name]
if ($null -eq $path) { throw "Unknown module name: $Name" }

$start = '__START__'
$end = '__END__'
function Write-Marked([string]$Text) {
    [Console]::Out.Write($start)
    [Console]::Out.Write($Text)
    [Console]::Out.Write($end)
    [Console]::Out.Flush()
}

if ($Action -eq 'dot_source') {
    $before = @(Get-Variable).Name
    $capturedOut = @(. $path)
    $after = @(Get-Variable).Name
    $skip = @('before', 'after', 'capturedOut', 'skip', 'added', '_', 'PSItem')
    $added = @($after | Where-Object { $skip -notcontains $_ -and $before -notcontains $_ })
    $info = [ordered]@{
        OutputCount = $capturedOut.Count
        AddedVariables = @($added)
        HasGetLogo = [bool](Get-Command -Name Get-Logo -ErrorAction SilentlyContinue)
        HasShowLogo = [bool](Get-Command -Name Show-Logo -ErrorAction SilentlyContinue)
    }
    Write-Marked (ConvertTo-Json -InputObject $info -Depth 4 -Compress)
    exit 0
}

. $path

switch ($Action) {
    'print' {
        [Console]::Out.Write($start)
        [Console]::Out.Flush()
        Show-Logo
        [Console]::Out.Write($end)
        [Console]::Out.Flush()
    }
    'capture' {
        $captured = Show-Logo
        Write-Marked ([string]@($captured).Count)
    }
    'dump' {
        $logo = Get-Logo
        if ($logo.Lines -isnot [array]) { throw 'Get-Logo Lines is not an array' }
        foreach ($line in $logo.Lines) {
            if ($line -isnot [array]) { throw 'A Get-Logo line is not an array' }
        }
        Write-Marked (ConvertTo-Json -InputObject $logo -Depth 5 -Compress)
    }
    default { throw "Unknown action: $Action" }
}
""".strip()


class PowerShellProject:
    """A directory of exported `logo.ps1` modules and one parameterized runner script."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.pwsh = require_tool("pwsh")
        self.modules: dict[str, Path] = {}
        self.runner = self.root / "logo_runner.ps1"
        self._script_count = 0

    def add_eject(self, name: str = "default", *, font: str = FONT, mode: str = "diagonal") -> Path:
        """Export `demo` with `eject` into `<root>/<name>/logo.ps1` and register it."""
        target = self.root / name / "logo.ps1"
        result = eject("powershell", target, font=font, mode=mode)
        assert result.exit_code == 0, result.output
        # The exported script must stand alone without the reference art next to it.
        reference = target.parent / "logo.txt"
        if reference.exists():
            reference.unlink()
        self.modules[name] = target
        return target

    def add_spans(self, name: str, lines: list[list[Span]], *, mode: str = "diagonal") -> Path:
        """Write `build_module(lines)` to `<root>/<name>/logo.ps1` (UTF-8 with BOM)."""
        source = powershell_scaffold.build_module(lines, mode=mode, colors=COLORS)
        target = self.root / name / "logo.ps1"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source, encoding="utf-8-sig", newline="\n")
        self.modules[name] = target
        return target

    def build(self) -> PowerShellProject:
        """Write the runner that dot-sources one module per invocation."""
        assert self.modules, "register at least one module before build()"
        entries = "\n".join(
            f"    {_quote(name)} = {_quote(str(path.resolve()))}"
            for name, path in sorted(self.modules.items())
        )
        source = (
            RUNNER_TEMPLATE.replace("@MODULES@", entries)
            .replace("__START__", START_MARKER)
            .replace("__END__", END_MARKER)
        )
        self.runner.write_text(source, encoding="utf-8-sig", newline="\n")
        return self

    def command(self, action: str = "print", name: str = "default") -> list[str]:
        """The command list to pass to `run_program` (or `subprocess.run`)."""
        return [
            self.pwsh,
            "-NoLogo",
            "-NoProfile",
            "-File",
            str(self.runner),
            "-Action",
            action,
            "-Name",
            name,
        ]

    def run(
        self,
        name: str = "default",
        env: dict[str, str] | None = None,
        *,
        terminal: bool = True,
        action: str = "print",
    ) -> tuple[int, bytes, bytes]:
        """Run `action` on module `name`; `stdout` has helper markers removed.

        For `action="print"`, the result is the exact logo bytes (empty when silent).
        For other actions, it is whatever the runner wrote between the markers.
        """
        code, out, err = run_program(
            self.command(action, name), self.root, env or {}, terminal=terminal
        )
        try:
            cleaned = extract_output(out) if action == "print" else extract_between(out)
        except AssertionError:
            return code, out, err
        return code, cleaned, err

    def data(self, name: str = "default") -> dict:
        """Run `Get-Logo` (with array shape checks) and return the parsed object."""
        code, out, err = self.run(name, action="dump", terminal=False)
        assert code == 0, f"Get-Logo failed ({code}): {err.decode(errors='replace')}"
        return json.loads(out.decode("utf-8"))

    def run_script(
        self,
        code: str,
        env: dict[str, str] | None = None,
        *,
        terminal: bool = False,
        strict: bool = True,
    ) -> tuple[int, bytes, bytes]:
        """Run an arbitrary snippet in a fresh script file under `<root>`."""
        self._script_count += 1
        script = self.root / f"snippet_{self._script_count}.ps1"
        prefix = (
            "Set-StrictMode -Version Latest\n$ErrorActionPreference = 'Stop'\n" if strict else ""
        )
        script.write_text(prefix + code + "\n", encoding="utf-8-sig", newline="\n")
        return run_program(
            [self.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)],
            self.root,
            env or {},
            terminal=terminal,
        )
