# ASCII logo

Generated with [logolith](https://github.com/alejandro-meza/logolith). This directory contains the colored art as a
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

## Generating it again

The exact command is at the top of `logo.ps1`.
Run it from the project root after updating logolith, or with another font, mode or
colors to change the logo. It overwrites these files.
