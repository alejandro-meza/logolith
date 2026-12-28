# Generated with logolith: https://github.com/alejandro-meza/logolith
# Version 0.4.0. To install it: pipx install logolith==0.4.0
# To generate this file again, run in Bash from the project root:
#   logolith eject demo --format powershell --font smblock --mode diagonal \
#       --colors '#ea580c,#b3497c,#7c3aed' \
#       -o tests/fixtures/eject/powershell_diagonal/logo.ps1 \
#       --readme-out tests/fixtures/eject/powershell_diagonal/README.md
# Art in mode "diagonal" with colors #ea580c, #b3497c, #7c3aed, with the colors already resolved.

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
        , @(
            [pscustomobject]@{ Text = ' '; Rgb = @(234, 88, 12); Ansi256 = 166 }
            [pscustomobject]@{ Text = ' '; Rgb = @(227, 86, 27); Ansi256 = 166 }
            [pscustomobject]@{ Text = '▌'; Rgb = @(219, 84, 42); Ansi256 = 166 }
            [pscustomobject]@{ Text = ' '; Rgb = @(212, 82, 57); Ansi256 = 167 }
            [pscustomobject]@{ Text = ' '; Rgb = @(205, 80, 72); Ansi256 = 167 }
            [pscustomobject]@{ Text = ' '; Rgb = @(197, 78, 87); Ansi256 = 167 }
            [pscustomobject]@{ Text = ' '; Rgb = @(190, 76, 102); Ansi256 = 131 }
            [pscustomobject]@{ Text = ' '; Rgb = @(183, 74, 117); Ansi256 = 132 }
            [pscustomobject]@{ Text = ' '; Rgb = @(175, 72, 132); Ansi256 = 132 }
            [pscustomobject]@{ Text = ' '; Rgb = @(168, 70, 147); Ansi256 = 132 }
            [pscustomobject]@{ Text = ' '; Rgb = @(161, 68, 162); Ansi256 = 133 }
            [pscustomobject]@{ Text = ' '; Rgb = @(153, 66, 177); Ansi256 = 97 }
            [pscustomobject]@{ Text = ' '; Rgb = @(146, 64, 192); Ansi256 = 97 }
        )
        , @(
            [pscustomobject]@{ Text = '▞'; Rgb = @(227, 86, 27); Ansi256 = 166 }
            [pscustomobject]@{ Text = '▀'; Rgb = @(219, 84, 42); Ansi256 = 166 }
            [pscustomobject]@{ Text = '▌'; Rgb = @(212, 82, 57); Ansi256 = 167 }
            [pscustomobject]@{ Text = '▞'; Rgb = @(205, 80, 72); Ansi256 = 167 }
            [pscustomobject]@{ Text = '▀'; Rgb = @(197, 78, 87); Ansi256 = 167 }
            [pscustomobject]@{ Text = '▖'; Rgb = @(190, 76, 102); Ansi256 = 131 }
            [pscustomobject]@{ Text = '▛'; Rgb = @(183, 74, 117); Ansi256 = 132 }
            [pscustomobject]@{ Text = '▚'; Rgb = @(175, 72, 132); Ansi256 = 132 }
            [pscustomobject]@{ Text = '▀'; Rgb = @(168, 70, 147); Ansi256 = 132 }
            [pscustomobject]@{ Text = '▖'; Rgb = @(161, 68, 162); Ansi256 = 133 }
            [pscustomobject]@{ Text = '▞'; Rgb = @(153, 66, 177); Ansi256 = 97 }
            [pscustomobject]@{ Text = '▀'; Rgb = @(146, 64, 192); Ansi256 = 97 }
            [pscustomobject]@{ Text = '▖'; Rgb = @(139, 62, 207); Ansi256 = 98 }
        )
        , @(
            [pscustomobject]@{ Text = '▌'; Rgb = @(219, 84, 42); Ansi256 = 166 }
            [pscustomobject]@{ Text = ' '; Rgb = @(212, 82, 57); Ansi256 = 167 }
            [pscustomobject]@{ Text = '▌'; Rgb = @(205, 80, 72); Ansi256 = 167 }
            [pscustomobject]@{ Text = '▛'; Rgb = @(197, 78, 87); Ansi256 = 167 }
            [pscustomobject]@{ Text = '▀'; Rgb = @(190, 76, 102); Ansi256 = 131 }
            [pscustomobject]@{ Text = ' '; Rgb = @(183, 74, 117); Ansi256 = 132 }
            [pscustomobject]@{ Text = '▌'; Rgb = @(175, 72, 132); Ansi256 = 132 }
            [pscustomobject]@{ Text = '▐'; Rgb = @(168, 70, 147); Ansi256 = 132 }
            [pscustomobject]@{ Text = ' '; Rgb = @(161, 68, 162); Ansi256 = 133 }
            [pscustomobject]@{ Text = '▌'; Rgb = @(153, 66, 177); Ansi256 = 97 }
            [pscustomobject]@{ Text = '▌'; Rgb = @(146, 64, 192); Ansi256 = 97 }
            [pscustomobject]@{ Text = ' '; Rgb = @(139, 62, 207); Ansi256 = 98 }
            [pscustomobject]@{ Text = '▌'; Rgb = @(131, 60, 222); Ansi256 = 98 }
        )
        , @(
            [pscustomobject]@{ Text = '▝'; Rgb = @(212, 82, 57); Ansi256 = 167 }
            [pscustomobject]@{ Text = '▀'; Rgb = @(205, 80, 72); Ansi256 = 167 }
            [pscustomobject]@{ Text = '▘'; Rgb = @(197, 78, 87); Ansi256 = 167 }
            [pscustomobject]@{ Text = '▝'; Rgb = @(190, 76, 102); Ansi256 = 131 }
            [pscustomobject]@{ Text = '▀'; Rgb = @(183, 74, 117); Ansi256 = 132 }
            [pscustomobject]@{ Text = '▘'; Rgb = @(175, 72, 132); Ansi256 = 132 }
            [pscustomobject]@{ Text = '▘'; Rgb = @(168, 70, 147); Ansi256 = 132 }
            [pscustomobject]@{ Text = '▝'; Rgb = @(161, 68, 162); Ansi256 = 133 }
            [pscustomobject]@{ Text = ' '; Rgb = @(153, 66, 177); Ansi256 = 97 }
            [pscustomobject]@{ Text = '▘'; Rgb = @(146, 64, 192); Ansi256 = 97 }
            [pscustomobject]@{ Text = '▝'; Rgb = @(139, 62, 207); Ansi256 = 98 }
            [pscustomobject]@{ Text = '▀'; Rgb = @(131, 60, 222); Ansi256 = 98 }
            [pscustomobject]@{ Text = ' '; Rgb = @(124, 58, 237); Ansi256 = 99 }
        )
    )
    return [pscustomobject]@{ Width = 13; Lines = $lines }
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
