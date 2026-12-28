"""The integration guide of the PowerShell export, and the programs inside it."""

import re
from pathlib import Path

import pytest
from native_export import (
    TERMINALS,
    URL,
    assert_same_export,
    eject,
    expected_lines,
    expected_output,
    require_tool,
    run_program,
)

from logolith import powershell_scaffold, provenance, spans

FIXTURE = Path(__file__).parent / "fixtures" / "eject" / "powershell_diagonal"


def powershell_blocks(guide: str) -> list[str]:
    return re.findall(r"```powershell\n(.*?)```", guide, flags=re.S)


def clean_pwsh(output: bytes) -> bytes:
    """Drop the terminal framing pwsh writes around a script on a pseudo-terminal."""
    return output.replace(b"\x1b[?1h", b"").replace(b"\x1b=", b"").replace(b"\x1b[39;49m", b"")


def terminal_id(case):
    env, depth = case
    return f"{depth}-" + ",".join(f"{k}={v}" for k, v in sorted(env.items()))


def test_guide_covers_integration_and_silence_rules():
    guide = powershell_scaffold.build_readme()
    assert f"Generated with [logolith]({URL})" in guide
    for text in (
        "`logo.ps1`",
        "`logo.txt`",
        "`Get-Logo`",
        "`Show-Logo`",
        "`Width`",
        "`Lines`",
        "`Text`",
        "`Rgb`",
        "`Ansi256`",
        "byte order mark",
        "Windows PowerShell 5.1",
        "PowerShell 7.4",
        "execution policy",
        "Set-ExecutionPolicy",
        "captured output",
        "blank last line",
        "classic Windows console",
    ):
        assert text in guide
    for variable in ("NO_COLOR", "TERM", "COLORTERM", "WT_SESSION", "TERM_PROGRAM"):
        assert f"`{variable}`" in guide
    assert "## Generating it again" not in guide
    stamped = provenance.stamp_guide(guide, Path("logo/logo.ps1"), comment="#")
    assert stamped.count("## Generating it again") == 1
    assert "`logo.ps1`" in stamped.split("## Generating it again")[1]

    blocks = powershell_blocks(guide)
    assert len(blocks) == 2
    assert blocks[0].startswith('. "$PSScriptRoot/logo.ps1"')
    assert "Show-Logo" in blocks[0] and "Get-Logo" not in blocks[0]
    assert "Get-Logo" in blocks[1] and ".Lines" in blocks[1]


def test_fixture_matches_eject(tmp_path):
    result = eject("powershell", tmp_path / "logo.ps1")
    assert result.exit_code == 0, result.output
    assert_same_export(tmp_path / "logo.ps1", FIXTURE / "logo.ps1")
    assert (tmp_path / "README.md").read_bytes() == (FIXTURE / "README.md").read_bytes()


@pytest.fixture(scope="module")
def guide_scripts(tmp_path_factory):
    """Export `logo.ps1` and write both guide programs verbatim next to it."""
    pwsh = require_tool("pwsh")
    root = tmp_path_factory.mktemp("powershell-guide")
    result = eject("powershell", root / "logo.ps1")
    assert result.exit_code == 0, result.output
    (root / "logo.txt").unlink()

    blocks = powershell_blocks(powershell_scaffold.build_readme())
    scripts = []
    for name, block in zip(("print_logo.ps1", "draw_logo.ps1"), blocks, strict=True):
        script = root / name
        script.write_text(block, encoding="utf-8-sig", newline="\n")
        scripts.append(script)
    return pwsh, root, scripts


@pytest.mark.toolchain
def test_guide_programs_parse_without_errors(guide_scripts):
    pwsh, root, scripts = guide_scripts
    paths = ", ".join(f"'{script}'" for script in scripts)
    code = (
        "$failed = $false; "
        f"foreach ($path in @({paths})) {{ "
        "$tokens = $null; $errors = $null; "
        "[void][System.Management.Automation.Language.Parser]::ParseFile("
        "$path, [ref]$tokens, [ref]$errors); "
        "if ($errors.Count -gt 0) { $errors | ForEach-Object { [Console]::Error.WriteLine($_) }; "
        "$failed = $true } }; "
        "if ($failed) { exit 1 }"
    )
    command = [pwsh, "-NoLogo", "-NoProfile", "-Command", code]
    assert run_program(command, root, {}, terminal=False) == (0, b"", b"")


@pytest.mark.toolchain
@pytest.mark.parametrize("case", TERMINALS, ids=terminal_id)
def test_first_block_prints_expected_output_on_a_terminal(guide_scripts, case):
    env, depth = case
    pwsh, root, (print_script, _) = guide_scripts
    command = [pwsh, "-NoLogo", "-NoProfile", "-File", str(print_script)]
    code, out, err = run_program(command, root, env, terminal=True)
    assert code == 0 and err == b""
    assert clean_pwsh(out) == expected_output(expected_lines(), depth)


@pytest.mark.toolchain
def test_first_block_is_silent_when_redirected(guide_scripts):
    pwsh, root, (print_script, _) = guide_scripts
    command = [pwsh, "-NoLogo", "-NoProfile", "-File", str(print_script)]
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor", "WT_SESSION": "id"}
    assert run_program(command, root, env, terminal=False) == (0, b"", b"")


@pytest.mark.toolchain
def test_show_logo_does_not_mix_with_captured_output(guide_scripts):
    pwsh, root, _ = guide_scripts
    snippet = (
        '. "$PSScriptRoot/logo.ps1"\n'
        "$output = Show-Logo\n"
        '[Console]::Out.Write("captured=" + @($output).Count + ":end")\n'
    )
    script = root / "capture.ps1"
    script.write_text(snippet, encoding="utf-8-sig", newline="\n")
    command = [pwsh, "-NoLogo", "-NoProfile", "-File", str(script)]
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    code, out, err = run_program(command, root, env, terminal=True)
    assert code == 0 and err == b""
    assert clean_pwsh(out) == expected_output(expected_lines(), "truecolor") + b"captured=0:end"


@pytest.mark.toolchain
def test_second_block_draws_the_data_by_hand(guide_scripts):
    pwsh, root, (_, draw_script) = guide_scripts
    command = [pwsh, "-NoLogo", "-NoProfile", "-File", str(draw_script)]
    expected = expected_output(expected_lines(), "truecolor")
    assert run_program(command, root, {}, terminal=False) == (0, expected, b"")
    code, out, err = run_program(command, root, {}, terminal=True)
    assert code == 0 and err == b""
    assert clean_pwsh(out) == expected


@pytest.mark.toolchain
def test_guide_width_matches_get_logo_width(guide_scripts):
    pwsh, root, _ = guide_scripts
    code = '. "$PSScriptRoot/logo.ps1"\n$logo = Get-Logo\n[Console]::Out.Write($logo.Width)\n'
    script = root / "width.ps1"
    script.write_text(code, encoding="utf-8-sig", newline="\n")
    command = [pwsh, "-NoLogo", "-NoProfile", "-File", str(script)]
    result = run_program(command, root, {}, terminal=False)
    assert result == (0, str(spans.width(expected_lines())).encode(), b"")
