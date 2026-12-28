"""Printing and silence of the PowerShell export (`Show-Logo`) on a terminal and on a pipe."""

import json
import os
import pty
import select
import subprocess
import time
from pathlib import Path

import pytest
from native_export import TERMINALS, expected_lines, expected_output, require_tool, run_program
from powershell_tools import (
    END_MARKER,
    START_MARKER,
    PowerShellProject,
    extract_between,
    extract_output,
)

_HOST_RESET = b"\x1b[39;49m"
_TRUECOLOR = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
_TERMINAL_IDS = [f"{depth or 'silent'}-{index}" for index, (_, depth) in enumerate(TERMINALS)]


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    require_tool("pwsh")
    ps = PowerShellProject(tmp_path_factory.mktemp("powershell-terminal"))
    ps.add_eject("default")
    return ps.build()


def _caller(project, tmp_path: Path, body: str) -> Path:
    script = tmp_path / "caller.ps1"
    module = project.modules["default"]
    script.write_text(f". '{module}'\n{body}\n", encoding="utf-8-sig", newline="\n")
    return script


@pytest.mark.toolchain
@pytest.mark.parametrize(("env", "depth"), TERMINALS, ids=_TERMINAL_IDS)
def test_pseudo_terminal_matches_expected_bytes(project, env, depth):
    code, out, err = project.run("default", env, terminal=True)
    assert (code, out, err) == (0, expected_output(expected_lines(), depth), b"")


@pytest.mark.toolchain
@pytest.mark.parametrize(("env", "depth"), TERMINALS, ids=_TERMINAL_IDS)
def test_pipe_writes_no_bytes_at_all_and_exits_zero(project, env, depth):
    module = project.modules["default"]
    command = [
        project.pwsh,
        "-NoLogo",
        "-NoProfile",
        "-Command",
        f". '{module}'; Show-Logo",
    ]
    assert run_program(command, project.root, env, terminal=False) == (0, b"", b"")


@pytest.mark.toolchain
def test_terminal_output_keeps_surrounding_text_order(project, tmp_path):
    script = _caller(
        project,
        tmp_path,
        "Write-Host 'BEFORE' -NoNewline\nShow-Logo\nWrite-Host 'AFTER' -NoNewline",
    )
    code, raw, err = run_program(
        [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)],
        project.root,
        _TRUECOLOR,
        terminal=True,
    )
    clean = raw.replace(_HOST_RESET, b"")
    expected = b"BEFORE" + expected_output(expected_lines(), "truecolor") + b"AFTER"
    assert (code, err) == (0, b"")
    assert expected in clean


@pytest.mark.toolchain
def test_pipe_output_keeps_surrounding_text_and_has_no_blank_lines(project, tmp_path):
    script = _caller(project, tmp_path, "Write-Output 'before'\nShow-Logo\nWrite-Output 'after'")
    command = [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)]
    assert run_program(command, project.root, _TRUECOLOR, terminal=False) == (
        0,
        b"before\nafter\n",
        b"",
    )


@pytest.mark.toolchain
@pytest.mark.parametrize("terminal", [True, False], ids=["pty", "pipe"])
def test_assignment_and_out_string_capture_nothing(project, tmp_path, terminal):
    body = "\n".join(
        [
            f"[Console]::Out.Write('{START_MARKER}')",
            "$x = Show-Logo",
            f"[Console]::Out.Write('{END_MARKER}')",
            "$s = Show-Logo | Out-String",
            "[Console]::Out.Write('RESULT:' + @($x).Count + ':' + $s.Length)",
        ]
    )
    script = _caller(project, tmp_path, body)
    code, raw, err = run_program(
        [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)],
        project.root,
        _TRUECOLOR,
        terminal=terminal,
    )
    assert (code, err) == (0, b"")
    clean = raw.replace(_HOST_RESET, b"")
    if terminal:
        logo = expected_output(expected_lines(), "truecolor")
        tail = START_MARKER.encode() + logo + END_MARKER.encode() + logo + b"RESULT:0:0"
    else:
        tail = START_MARKER.encode() + END_MARKER.encode() + b"RESULT:0:0"
    assert clean.endswith(tail), clean[-120:]


@pytest.mark.toolchain
@pytest.mark.parametrize(
    ("env", "depth"),
    [
        (_TRUECOLOR, "truecolor"),
        ({"TERM": "xterm-256color"}, "256"),
        ({"NO_COLOR": "1", "TERM": "xterm-256color"}, None),
    ],
)
@pytest.mark.parametrize("terminal", [True, False], ids=["pty", "pipe"])
def test_script_file_and_command_behave_the_same(project, tmp_path, env, depth, terminal):
    body = (
        f"[Console]::Out.Write('{START_MARKER}')\nShow-Logo\n[Console]::Out.Write('{END_MARKER}')"
    )
    script = _caller(project, tmp_path, body)
    file_result = run_program(
        [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)],
        project.root,
        env,
        terminal=terminal,
    )
    command_result = run_program(
        [project.pwsh, "-NoLogo", "-NoProfile", "-Command", f"& '{script}'"],
        project.root,
        env,
        terminal=terminal,
    )
    assert file_result == command_result
    code, raw, err = file_result
    assert (code, err) == (0, b"")
    expected = expected_output(expected_lines(), depth) if terminal else b""
    actual = extract_output(raw) if terminal else extract_between(raw)
    assert actual == expected


@pytest.mark.toolchain
def test_plaintext_rendering_prints_nothing_and_leaves_setting_untouched(project, tmp_path):
    body = "\n".join(
        [
            "$PSStyle.OutputRendering = 'PlainText'",
            f"[Console]::Out.Write('{START_MARKER}')",
            "Show-Logo",
            f"[Console]::Out.Write('{END_MARKER}')",
            "[Console]::Out.Write('AFTER:' + $PSStyle.OutputRendering)",
        ]
    )
    script = _caller(project, tmp_path, body)
    code, raw, err = run_program(
        [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)],
        project.root,
        _TRUECOLOR,
        terminal=True,
    )
    clean = raw.replace(_HOST_RESET, b"")
    assert (code, err) == (0, b"")
    assert clean.endswith(START_MARKER.encode() + END_MARKER.encode() + b"AFTER:PlainText")


@pytest.mark.toolchain
def test_ansi_rendering_setting_is_restored_after_printing(project, tmp_path):
    body = "\n".join(
        [
            "$PSStyle.OutputRendering = 'Ansi'",
            f"[Console]::Out.Write('{START_MARKER}')",
            "Show-Logo",
            f"[Console]::Out.Write('{END_MARKER}')",
            "[Console]::Out.Write('AFTER:' + $PSStyle.OutputRendering)",
        ]
    )
    script = _caller(project, tmp_path, body)
    code, raw, err = run_program(
        [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)],
        project.root,
        _TRUECOLOR,
        terminal=True,
    )
    clean = raw.replace(_HOST_RESET, b"")
    logo = expected_output(expected_lines(), "truecolor")
    tail = START_MARKER.encode() + logo + END_MARKER.encode() + b"AFTER:Ansi"
    assert (code, err) == (0, b"")
    assert clean.endswith(tail)


@pytest.mark.toolchain
@pytest.mark.parametrize("terminal", [True, False], ids=["pty", "pipe"])
def test_dot_sourcing_prints_nothing_and_creates_no_variables(project, terminal):
    code, out, err = project.run(action="dot_source", env=_TRUECOLOR, terminal=terminal)
    assert (code, err) == (0, b"")
    assert json.loads(out) == {
        "OutputCount": 0,
        "AddedVariables": [],
        "HasGetLogo": True,
        "HasShowLogo": True,
    }


@pytest.mark.toolchain
@pytest.mark.parametrize("preference", ["Continue", "Stop"])
def test_closed_terminal_reaches_write_and_does_not_stop_program(project, tmp_path, preference):
    # The write fails with EIO on the slave. With "Stop" that would end the program.
    script = _caller(
        project,
        tmp_path,
        "\n".join(
            [
                f"$ErrorActionPreference = '{preference}'",
                "[Console]::Error.WriteLine('READY')",
                "[Console]::Error.Flush()",
                "[Console]::In.ReadLine() | Out-Null",
                "Show-Logo -Verbose",
                "[Console]::Error.WriteLine('AFTER_OK')",
            ]
        ),
    )
    master, slave = pty.openpty()
    process = subprocess.Popen(
        [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)],
        cwd=project.root,
        env={"PATH": os.environ["PATH"], **_TRUECOLOR},
        stdin=subprocess.PIPE,
        stdout=slave,
        stderr=subprocess.PIPE,
    )
    os.close(slave)
    try:
        prefix, deadline = b"", time.monotonic() + 30
        stderr_fd = process.stderr.fileno()
        while b"READY" not in prefix:
            remaining = deadline - time.monotonic()
            assert remaining > 0 and select.select([stderr_fd], [], [], remaining)[0], prefix
            chunk = os.read(stderr_fd, 4096)
            assert chunk, prefix
            prefix += chunk
        # Close the terminal only after the child is ready and before Show-Logo writes.
        os.close(master)
        master = None
        process.stdin.write(b"continue\n")
        process.stdin.close()
        process.stdin = None
        _, rest = process.communicate(timeout=30)
    finally:
        if master is not None:
            os.close(master)
        if process.poll() is None:
            process.kill()
            process.wait()

    errors = prefix + rest
    assert process.returncode == 0, errors
    assert errors.split() == [b"READY", b"AFTER_OK"]


@pytest.mark.toolchain
def test_dev_full_output_does_not_stop_program(project, tmp_path):
    # /dev/full is a character device, not a tty, so [Console]::IsOutputRedirected is
    # true and Show-Logo returns before writing: it never reaches the failing write.
    full = Path("/dev/full")
    if not full.exists():
        pytest.skip("/dev/full is not available")
    script = _caller(
        project,
        tmp_path,
        "Show-Logo\n[Console]::Error.Write('SURVIVED')",
    )
    with full.open("wb") as sink:
        result = subprocess.run(
            [project.pwsh, "-NoLogo", "-NoProfile", "-File", str(script)],
            cwd=project.root,
            env={"PATH": os.environ["PATH"], **_TRUECOLOR},
            stdout=sink,
            stderr=subprocess.PIPE,
            timeout=30,
        )
    assert result.returncode == 0
    assert result.stderr == b"SURVIVED"
