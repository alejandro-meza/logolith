"""The PowerShell script and the guide that `eject --format powershell` writes.

The colors are resolved here and written next to the text, so the script only formats
escape sequences and never computes a gradient of its own.
"""

from __future__ import annotations

import re

from .scaffold import PROJECT_URL
from .spans import Span, width

_QUOTES = "'\u2018\u2019\u201a\u201b"

MODULE_TEMPLATE = r"""# Generated with logolith: @PROJECT_URL@
# Art in mode "@MODE@" with colors @COLORS@, with the colors already resolved.

function Get-Logo {
    <#
    .SYNOPSIS
        Returns the logo with its width and colored spans.
    .DESCRIPTION
        Returns one object with Width (terminal columns) and Lines. Lines is an array
        of lines, and each line is an array of spans with Text, Rgb and Ansi256.
    .EXAMPLE
        $logo = Get-Logo
        $logo.Lines[0] | ForEach-Object { $_.Text }
    #>
    [CmdletBinding()]
    [OutputType([pscustomobject])]
    param()

    $lines = @(
@LINES@
    )
    return [pscustomobject]@{ Width = @WIDTH@; Lines = $lines }
}

function Show-Logo {
    <#
    .SYNOPSIS
        Prints the logo in bold and color on a terminal.
    .DESCRIPTION
        Prints nothing when standard output is not a terminal, NO_COLOR is not empty,
        TERM is dumb, or TERM is empty and so are WT_SESSION and TERM_PROGRAM.
        Uses 24-bit color when COLORTERM is truecolor or 24bit, or WT_SESSION is not
        empty, and the 256-color palette otherwise. Also prints nothing if
        $PSStyle.OutputRendering is PlainText.
    .EXAMPLE
        Show-Logo
    #>
    [CmdletBinding()]
    [OutputType([void])]
    param()

    if ([Console]::IsOutputRedirected) { return }
    [string]$noColor = $env:NO_COLOR
    [string]$term = $env:TERM
    [string]$wtSession = $env:WT_SESSION
    [string]$termProgram = $env:TERM_PROGRAM
    [string]$colorTerm = $env:COLORTERM
    if ($noColor.Length -gt 0 -or $term -ceq 'dumb') { return }
    if ($term.Length -eq 0 -and $wtSession.Length -eq 0 -and $termProgram.Length -eq 0) { return }

    # PowerShell 7 turns to PlainText when NO_COLOR is defined, even if it is empty. In any
    # other case PlainText is a choice of the user, who wants no escape sequences.
    # Windows PowerShell 5.1 has no $PSStyle: asking for it this way gives $null, not an error.
    $style = $ExecutionContext.SessionState.PSVariable.GetValue('PSStyle')
    $plainText = $null -ne $style -and "$($style.OutputRendering)" -eq 'PlainText'
    if ($plainText -and -not (Test-Path -Path Env:NO_COLOR)) { return }

    $trueColor = $colorTerm -ceq 'truecolor' -or $colorTerm -ceq '24bit' -or $wtSession.Length -gt 0
    $esc = [char]27
    $logo = Get-Logo
    $builder = [System.Text.StringBuilder]::new()
    foreach ($line in $logo.Lines) {
        foreach ($span in $line) {
            if ($trueColor) {
                [void]$builder.Append("${esc}[1;38;2;$($span.Rgb[0]);$($span.Rgb[1]);$($span.Rgb[2])m$($span.Text)")
            } else {
                [void]$builder.Append("${esc}[1;38;5;$($span.Ansi256)m$($span.Text)")
            }
        }
        [void]$builder.Append("${esc}[0m" + [Environment]::NewLine)
    }

    try {
        # PlainText would remove the escape sequences.
        if ($plainText) { $style.OutputRendering = 'Host' }
        Write-Host $builder.ToString() -NoNewline -ErrorAction Stop
    } catch {
        # A closed terminal is not a reason to stop the program.
        $null = $_
    } finally {
        if ($plainText) { $style.OutputRendering = 'PlainText' }
    }
}
"""

README_TEMPLATE = """# ASCII logo

Generated with [logolith]({project_url}). This directory contains the colored art as a
PowerShell script, with its colors already resolved:

- `logo.ps1`: defines `Get-Logo` and `Show-Logo`, and uses only built-in PowerShell
  features. Its suggested path is `logo/logo.ps1`, and it is UTF-8 with a byte order mark.
- `logo.txt`, if it was exported: only a readable reference. The script never reads it.
- `README.md`: this guide.

## Printing the logo

The script needs Windows PowerShell 5.1 or PowerShell 7.4 and later. Put `logo.ps1` next
to the program below (if you keep it at `logo/logo.ps1`, dot-source that path instead),
save the program as `main.ps1` and run it with `pwsh -File main.ps1` or, on Windows
PowerShell, `powershell -File main.ps1`:

```powershell
. "$PSScriptRoot/logo.ps1"
Show-Logo
```

Dot-sourcing loads the script into the current scope: it only defines `Get-Logo` and
`Show-Logo`, without printing anything or creating variables. Keep `logo.ps1` saved with
its byte order mark (BOM). Windows PowerShell 5.1 reads scripts without a BOM in the local
code page, which corrupts the Unicode blocks, and editors or hooks that strip the BOM
break it there. The BOM is part of the export, also on standard output.

On Windows, an execution policy can block local scripts. If loading `logo.ps1` fails
because scripts are disabled, check `Get-ExecutionPolicy -List` and, only if needed,
allow local scripts for your user with
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. On PowerShell 7 for Linux and
macOS the default policy already runs local scripts.

`Show-Logo` prints with `Write-Host`, so the logo never mixes with captured output: in
`$output = Show-Logo` the logo still goes to the console and `$output` stays empty. It
never interrupts the program. PowerShell shows objects waiting to be formatted as a table
after the logo: send them through `Out-Host` if they must come first. It prints nothing when:

- standard output is not a terminal (for example, a pipe or a redirected file);
- `NO_COLOR` is not empty;
- `TERM` is `dumb`;
- `TERM` is empty or unset, and so are `WT_SESSION` and `TERM_PROGRAM`;
- `$PSStyle.OutputRendering` is `PlainText` and `NO_COLOR` is unset (PowerShell 7).

The classic Windows console sets none of `TERM`, `WT_SESSION` or `TERM_PROGRAM`, so it
shows no logo rather than raw escape codes. Windows Terminal sets `WT_SESSION`.

`Show-Logo` draws in bold and resets the style at the end of every line. It uses 24-bit
color when `COLORTERM` is `truecolor` or `24bit`, or when `WT_SESSION` is not empty, and
the 256-color palette otherwise.

## Drawing the data by hand

If your program already draws to the terminal, use `Get-Logo` instead of `Show-Logo`. It
returns an object with `Width` and `Lines`. `Width` is the number of terminal columns the
art takes up (counting two columns for double-width characters), so you can place text
next to it or check that it fits. `Lines` is an array of lines, each an array of spans
from left to right with `Text`, `Rgb` (red, green and blue, 0-255) and `Ansi256` (an
index into the 256-color palette). Keep the trailing spaces of `Text`.

This program draws the art by hand with 24-bit sequences and writes straight to standard
output, so it draws even into a pipe or a file:

```powershell
. "$PSScriptRoot/logo.ps1"

$logo = Get-Logo
$esc = [char]27
foreach ($line in $logo.Lines) {
    foreach ($span in $line) {
        [Console]::Out.Write("${esc}[1;38;2;$($span.Rgb[0]);$($span.Rgb[1]);$($span.Rgb[2])m$($span.Text)")
    }
    [Console]::Out.Write("${esc}[0m`n")
}
```

For a 256-color terminal, write `${esc}[1;38;5;$($span.Ansi256)m$($span.Text)` instead of
the 24-bit sequence. Drawing by hand skips the terminal checks of `Show-Logo`, so apply
the rules above yourself if you do not want output in a pipe or with `NO_COLOR`.

If you place text next to the logo, note that many fonts end with a blank last line that
only has spaces. Skip it when drawing if it gets in the way: it is kept because the
colors were calculated with it.

## Reference file and updates

`logo.txt` is only a readable reference: neither `Get-Logo` nor `Show-Logo` reads it, and
editing it changes nothing in the script. To change the logo, its font, colors or mode,
run `logolith eject` again instead of editing the art by hand.
"""


def _literal(text: str) -> str:
    """A PowerShell single-quoted string expression that holds `text` exactly.

    PowerShell closes single-quoted strings on straight and typographic single quotes,
    so all five are doubled. Non-printable characters go through [char] conversions so
    they stay visible and survive editors that mangle invisible characters.
    """
    parts: list[str] = []
    literal: list[str] = []

    def flush() -> None:
        if literal:
            parts.append("'" + "".join(literal) + "'")
            literal.clear()

    for char in text:
        if char in _QUOTES:
            literal.append(char * 2)
        elif char.isprintable():
            literal.append(char)
        else:
            flush()
            code = ord(char)
            if code <= 0xFFFF:
                parts.append(f"[char]0x{code:04x}")
            else:
                parts.append(f"[char]::ConvertFromUtf32(0x{code:x})")
    flush()
    if len(parts) == 1 and parts[0].startswith("'"):
        return parts[0]
    return "[string]::Concat(" + ", ".join(parts) + ")"


def build_module(lines: list[list[Span]], *, mode: str, colors: list[str]) -> str:
    """The complete `logo.ps1` text, without BOM (cli.py writes it as UTF-8 with BOM)."""
    rendered = []
    for line in lines:
        if not line:
            rendered.append("        , @()")
            continue
        spans = "\n".join(
            f"            [pscustomobject]@{{ Text = {_literal(span.text)}; "
            f"Rgb = @({span.rgb[0]}, {span.rgb[1]}, {span.rgb[2]}); Ansi256 = {span.ansi256} }}"
            for span in line
        )
        rendered.append(f"        , @(\n{spans}\n        )")
    clean_mode = " ".join(mode.split())
    values = {
        "PROJECT_URL": PROJECT_URL,
        "MODE": clean_mode,
        "COLORS": ", ".join(colors),
        "LINES": "\n".join(rendered),
        "WIDTH": str(width(lines)),
    }
    # In one pass: the art may contain the text of a placeholder.
    return re.sub(f"@({'|'.join(values)})@", lambda match: values[match[1]], MODULE_TEMPLATE)


def build_readme() -> str:
    """The integration guide that goes with `logo.ps1`."""
    return README_TEMPLATE.replace("{project_url}", PROJECT_URL)
