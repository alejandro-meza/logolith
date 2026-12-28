"""Terminal output and silence of the C# export (`Logo.Print()`)."""

import os
import select
import subprocess
from pathlib import Path

import pytest
from csharp_tools import CSharpProject, strip_startup
from native_export import (
    HARD_LINES,
    TERMINALS,
    expected_lines,
    expected_output,
    require_tool,
    run_program,
)

pytestmark = pytest.mark.toolchain


def _terminal_id(case):
    env, depth = case
    return f"{depth}-" + ",".join(f"{k}={v}" for k, v in sorted(env.items()))


@pytest.fixture(scope="module")
def csharp_terminal_app(tmp_path_factory):
    require_tool("dotnet")
    root = tmp_path_factory.mktemp("csharp-terminal") / "project"
    project = CSharpProject(root)
    project.add_eject("default")
    project.add_spans("hard", HARD_LINES)
    default_logo = f"{project.namespaces['default']}.Logo"
    hard_logo = f"{project.namespaces['hard']}.Logo"
    program = f"""
internal static class Program
{{
    private static int Main(string[] args)
    {{
        switch (args[0])
        {{
            case "hard":
                {hard_logo}.Print();
                return 0;
            case "around":
                global::System.Console.Out.Write("before-logo\\n");
                {default_logo}.Print();
                global::System.Console.Out.Write("after-logo\\n");
                return 0;
            case "sync":
                global::System.Console.Error.Write(
                    global::System.Console.IsOutputRedirected
                        ? "redirected=True\\n"
                        : "redirected=False\\n");
                global::System.Console.Error.Flush();
                global::System.Console.In.ReadLine();
                {default_logo}.Print();
                global::System.Console.Error.Write("after-print\\n");
                global::System.Console.Error.Flush();
                return 7;
            default:
                {default_logo}.Print();
                return 0;
        }}
    }}
}}
"""
    return project.build(program)


@pytest.mark.parametrize("case", TERMINALS, ids=_terminal_id)
def test_terminal_output_matches_expected_bytes(csharp_terminal_app, case):
    env, depth = case
    code, out, err = csharp_terminal_app.run("print", env=env, terminal=True, strip=False)
    assert (code, err) == (0, b"")
    expected = expected_output(expected_lines(), depth)
    if depth is None:
        # Silent terminals never touch Console, so not even .NET startup bytes appear.
        assert out == expected
    else:
        # .NET may write terminfo smkx sequences once when Console starts (D6).
        assert strip_startup(out) == expected


@pytest.mark.parametrize(
    "env",
    [
        {"TERM": "xterm-256color", "NO_COLOR": "0"},
        {"TERM": "xterm-256color", "NO_COLOR": "true", "COLORTERM": "truecolor"},
        {"TERM": "dumb", "COLORTERM": "truecolor", "WT_SESSION": "id"},
    ],
    ids=["no-color-0", "no-color-true", "dumb-with-wt"],
)
def test_no_color_or_dumb_emit_no_dotnet_sequences(csharp_terminal_app, env):
    code, out, err = csharp_terminal_app.run("print", env=env, terminal=True, strip=False)
    assert (code, out, err) == (0, b"", b"")


@pytest.mark.parametrize("case", TERMINALS, ids=_terminal_id)
def test_pipe_writes_zero_bytes_and_exits_zero(csharp_terminal_app, case):
    env, _ = case
    code, out, err = csharp_terminal_app.run("print", env=env, terminal=False, strip=False)
    assert (code, out, err) == (0, b"", b"")


@pytest.mark.parametrize(
    ("env", "depth"),
    [
        ({"TERM": "xterm-256color", "COLORTERM": "truecolor"}, "truecolor"),
        ({"TERM": "xterm-256color"}, "256"),
    ],
)
def test_spans_and_escapes_print_exact_bytes(csharp_terminal_app, env, depth):
    code, out, err = csharp_terminal_app.run("hard", env=env, terminal=True, strip=False)
    assert (code, err) == (0, b"")
    assert strip_startup(out) == expected_output(HARD_LINES, depth)


@pytest.mark.parametrize(
    ("env", "depth"),
    [
        ({"TERM": "xterm-256color", "COLORTERM": "24bit"}, "truecolor"),
        ({"TERM": "xterm-256color"}, "256"),
        ({"TERM": "xterm-256color", "NO_COLOR": "1"}, None),
    ],
)
def test_text_before_and_after_logo_keeps_order(csharp_terminal_app, env, depth):
    expected = b"before-logo\n" + expected_output(expected_lines(), depth) + b"after-logo\n"
    code, out, err = csharp_terminal_app.run("around", env=env, terminal=True, strip=False)
    assert (code, err) == (0, b"")
    assert strip_startup(out) == expected


def test_surrounding_text_survives_a_pipe_when_logo_is_silent(csharp_terminal_app, tmp_path):
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    result = run_program(csharp_terminal_app.command("around"), tmp_path, env, terminal=False)
    assert result == (0, b"before-logo\nafter-logo\n", b"")


@pytest.mark.skipif(os.name != "posix", reason="needs a Unix pseudo-terminal")
def test_closed_terminal_during_print_does_not_stop_the_program(csharp_terminal_app, tmp_path):
    # Synchronized child: it reports whether stdout is a tty, waits for our signal, and
    # only then calls Logo.Print(). Closing the pty master first makes the write itself
    # fail on a descriptor that is still a terminal (unlike /dev/full, which is not a tty
    # and makes Print() return before writing).
    import pty

    master, slave = pty.openpty()
    env = {
        "PATH": os.environ["PATH"],
        "TERM": "xterm-256color",
        "COLORTERM": "truecolor",
    }
    process = subprocess.Popen(
        csharp_terminal_app.command("sync"),
        cwd=tmp_path,
        env=env,
        stdin=subprocess.PIPE,
        stdout=slave,
        stderr=subprocess.PIPE,
    )
    os.close(slave)
    try:
        assert select.select([process.stderr], [], [], 30)[0], "child did not become ready"
        ready = process.stderr.readline()
        assert ready == b"redirected=False\n"
        os.close(master)
        master = -1
        process.stdin.write(b"\n")
        process.stdin.flush()
        process.stdin.close()
        process.stdin = None
        assert process.wait(timeout=30) == 7
        assert process.stderr.read() == b"after-print\n"
    finally:
        if master != -1:
            os.close(master)
        if process.poll() is None:
            process.kill()
            process.wait()
        process.stderr.close()
        if process.stdin is not None:
            process.stdin.close()


@pytest.mark.skipif(not Path("/dev/full").exists(), reason="needs /dev/full")
def test_full_device_does_not_stop_the_program(csharp_terminal_app, tmp_path):
    # /dev/full is not a tty, so Print() returns at IsOutputRedirected without reaching
    # the write; this checks the program still finishes cleanly with logo output aimed there.
    env = {
        "PATH": os.environ["PATH"],
        "TERM": "xterm-256color",
        "COLORTERM": "truecolor",
    }
    with open("/dev/full", "wb") as full:
        result = subprocess.run(
            csharp_terminal_app.command("sync"),
            cwd=tmp_path,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=full,
            stderr=subprocess.PIPE,
            timeout=30,
        )
    assert (result.returncode, result.stderr) == (7, b"redirected=True\nafter-print\n")


@pytest.mark.toolchain
@pytest.mark.parametrize("writer", ["closed", "ascii"])
def test_a_writer_of_the_host_that_fails_does_not_stop_the_program(tmp_path, writer):
    project = CSharpProject(tmp_path / "project")
    namespace = project.add_eject()
    setup = {
        "closed": "var writer = new System.IO.StringWriter(); writer.Dispose();",
        "ascii": "using var writer = new System.IO.StreamWriter(System.Console.OpenStandardOutput(), "
        "System.Text.Encoding.GetEncoding(20127, new System.Text.EncoderExceptionFallback(), "
        "new System.Text.DecoderExceptionFallback()));",
    }[writer]
    app = project.build(
        "internal static class Program\n{\n    private static void Main()\n    {\n"
        f"        {setup}\n        System.Console.SetOut(writer);\n"
        f"        {namespace}.Logo.Print();\n"
        '        System.Console.Error.Write("done");\n'
        "        System.Environment.Exit(0);\n    }\n}\n"
    )
    code, _, errors = run_program(app.command(), tmp_path, {"TERM": "xterm-256color"})
    assert (code, errors) == (0, b"done")
