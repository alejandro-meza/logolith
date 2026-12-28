"""Printing, silence and write-failure behavior of the C/C++ `logo.h` export."""

from __future__ import annotations

import os
import pty
import select
import shutil
import subprocess
from pathlib import Path

import pytest
from c_tools import build_program, eject_module, implementation_unit, write_module
from native_export import (
    HARD_LINES,
    TERMINALS,
    assert_same_export,
    expected_lines,
    expected_output,
    run_program,
)

FIXTURE_HEADER = Path(__file__).parent / "fixtures" / "eject" / "c_diagonal" / "logo.h"
BEFORE = b"before-logo\n"
AFTER = b"after-logo\n"

PRINT_MAIN = """
int main(void) {
    logo_print();
    return 0;
}
"""

SURROUND_C_MAIN = """
#include <stdio.h>
int main(void) {
    fputs("before-logo\\n", stdout);
    logo_print();
    fputs("after-logo\\n", stdout);
    return 0;
}
"""

SURROUND_CXX_MAIN = """
#include <iostream>
int main() {
    std::cout << "before-logo\\n" << std::flush;
    logo_print();
    std::cout << "after-logo\\n" << std::flush;
    return 0;
}
"""

WRITE_FILE_MAIN = """
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv) {
    FILE *out;
    if (argc != 3) {
        return 2;
    }
    out = fopen(argv[1], "wb");
    if (out == NULL) {
        return 3;
    }
    logo_write(out, strcmp(argv[2], "truecolor") == 0);
    return fclose(out) == 0 ? 0 : 4;
}
"""

WRITE_STDERR_MAIN = """
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv) {
    if (argc != 2) {
        return 2;
    }
    logo_write(stderr, strcmp(argv[1], "truecolor") == 0);
    return fflush(stderr) == 0 ? 0 : 3;
}
"""

WRITE_FULL_MAIN = """
#include <errno.h>
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv) {
    FILE *full;
    if (argc != 2) {
        return 2;
    }
    full = fopen("/dev/full", "wb");
    if (full == NULL) {
        return 3;
    }
    if (setvbuf(full, NULL, _IONBF, 0) != 0) {
        return 4;
    }
    errno = 0;
    logo_write(full, strcmp(argv[1], "truecolor") == 0);
    if (!ferror(full) || errno != ENOSPC) {
        return 5;
    }
    clearerr(full);
    (void)fclose(full);
    fputs("after failed write\\n", stdout);
    return 0;
}
"""

CLOSED_PTY_MAIN = """
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(int argc, char **argv) {
    int sync_fd;
    char token = '\\0';
    if (argc != 2) {
        return 2;
    }
    sync_fd = (int)strtol(argv[1], NULL, 10);
    if (!isatty(1)) {
        return 3;
    }
    fputs("ready\\n", stderr);
    (void)fflush(stderr);
    if (read(sync_fd, &token, 1) != 1) {
        return 4;
    }
    logo_print();
    logo_write(stdout, 1);
    (void)fflush(stdout);
    fputs("after logo\\n", stderr);
    return 0;
}
"""


def _terminal_id(case):
    env, depth = case
    label = "-".join(f"{key}={value}" for key, value in sorted(env.items())) or "empty-env"
    return f"{label}->{depth}"


@pytest.fixture(scope="module")
def programs(tmp_path_factory):
    root = tmp_path_factory.mktemp("c-terminal")
    header = eject_module(root / "export")
    (root / "export" / "logo.txt").unlink(missing_ok=True)
    special_header = write_module(root / "special-header", HARD_LINES)
    c_main = implementation_unit() + PRINT_MAIN
    cxx_main = implementation_unit() + PRINT_MAIN
    surround_c = implementation_unit() + SURROUND_C_MAIN
    surround_cpp = implementation_unit() + SURROUND_CXX_MAIN
    write_file = implementation_unit() + WRITE_FILE_MAIN
    write_stderr = implementation_unit() + WRITE_STDERR_MAIN

    def build(name, source, *, cxx=False, module_header=None):
        directory = root / name
        directory.mkdir()
        shutil.copyfile(module_header or header, directory / "logo.h")
        filename = "main.cpp" if cxx else "main.c"
        command = build_program(directory, {filename: source}, cxx=cxx, name="program")
        return command

    commands = {
        "print_c": build("print_c", c_main),
        "print_cpp": build("print_cpp", cxx_main, cxx=True),
        "surround_c": build("surround_c", surround_c),
        "surround_cpp": build("surround_cpp", surround_cpp, cxx=True),
        "write_file_c": build("write_file_c", write_file),
        "write_file_cpp": build("write_file_cpp", write_file, cxx=True),
        "write_stderr_c": build("write_stderr_c", write_stderr),
        "write_full_c": build("write_full_c", implementation_unit() + WRITE_FULL_MAIN),
        "closed_pty_c": build("closed_pty_c", implementation_unit() + CLOSED_PTY_MAIN),
        "special_write": build("special_write", write_file, module_header=special_header),
        "special_print": build("special_print", c_main, module_header=special_header),
    }
    return {"root": root, "header": header, "commands": commands}


def test_ejected_header_matches_fixture(tmp_path):
    header = eject_module(tmp_path / "export")
    assert_same_export(header, FIXTURE_HEADER)


@pytest.mark.toolchain
@pytest.mark.parametrize("case", TERMINALS, ids=_terminal_id)
@pytest.mark.parametrize("language", ["c", "cpp"])
def test_terminal_output_matches_exact_bytes(programs, language, case):
    env, depth = case
    command = programs["commands"][f"print_{language}"]
    actual = run_program(command, programs["root"], env, terminal=True)
    assert actual == (0, expected_output(expected_lines(), depth), b"")


@pytest.mark.toolchain
@pytest.mark.parametrize("case", TERMINALS, ids=_terminal_id)
@pytest.mark.parametrize("language", ["c", "cpp"])
def test_pipe_output_is_empty_and_exits_zero(programs, language, case):
    env, _ = case
    command = programs["commands"][f"print_{language}"]
    assert run_program(command, programs["root"], env, terminal=False) == (0, b"", b"")


@pytest.mark.toolchain
@pytest.mark.parametrize("case", TERMINALS, ids=_terminal_id)
@pytest.mark.parametrize("language", ["c", "cpp"])
def test_program_text_keeps_order_around_logo(programs, language, case):
    env, depth = case
    command = programs["commands"][f"surround_{language}"]
    expected = BEFORE + expected_output(expected_lines(), depth) + AFTER
    assert run_program(command, programs["root"], env, terminal=True) == (0, expected, b"")


@pytest.mark.toolchain
@pytest.mark.parametrize("language", ["c", "cpp"])
def test_program_text_keeps_order_when_logo_is_silent_on_pipe(programs, language):
    command = programs["commands"][f"surround_{language}"]
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
    assert run_program(command, programs["root"], env, terminal=False) == (
        0,
        BEFORE + AFTER,
        b"",
    )


@pytest.mark.toolchain
@pytest.mark.parametrize("language", ["c", "cpp"])
@pytest.mark.parametrize("depth", ["truecolor", "256"])
@pytest.mark.parametrize(
    "env", [{}, {"NO_COLOR": "1", "TERM": "dumb"}], ids=["no-env", "no-color-dumb"]
)
def test_logo_write_to_file_ignores_terminal_and_environment(
    programs, tmp_path, language, depth, env
):
    out_file = tmp_path / "written-logo.txt"
    command = programs["commands"][f"write_file_{language}"]
    # stdout is a terminal, and logo_write still writes only to its FILE*.
    assert run_program([*command, str(out_file), depth], programs["root"], env, terminal=True) == (
        0,
        b"",
        b"",
    )
    assert out_file.read_bytes() == expected_output(expected_lines(), depth)


@pytest.mark.toolchain
@pytest.mark.parametrize("depth", ["truecolor", "256"])
def test_logo_write_to_file_with_completely_empty_environment(programs, tmp_path, depth):
    out_file = tmp_path / "empty-env-logo.txt"
    command = programs["commands"]["write_file_c"]
    result = subprocess.run(
        [*command, str(out_file), depth],
        cwd=programs["root"],
        env={},
        capture_output=True,
        timeout=20,
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, b"", b"")
    assert out_file.read_bytes() == expected_output(expected_lines(), depth)


@pytest.mark.toolchain
@pytest.mark.parametrize("depth", ["truecolor", "256"])
def test_logo_write_to_non_terminal_pipe_file_pointer(programs, depth):
    command = [*programs["commands"]["write_stderr_c"], depth]
    # stderr is a pipe (never a terminal); with env={} it still receives the logo.
    result = subprocess.run(command, cwd=programs["root"], env={}, capture_output=True, timeout=20)
    assert (result.returncode, result.stdout) == (0, b"")
    assert result.stderr == expected_output(expected_lines(), depth)

    # Even with stdout on a pseudo-terminal and truecolor in the environment, the
    # chosen FILE* (stderr pipe) gets the requested depth and stdout stays empty.
    env = {"TERM": "xterm-256color", "COLORTERM": "truecolor", "NO_COLOR": "1"}
    assert run_program(command, programs["root"], env, terminal=True) == (
        0,
        b"",
        expected_output(expected_lines(), depth),
    )


@pytest.mark.toolchain
@pytest.mark.parametrize("depth", ["truecolor", "256"])
def test_logo_write_preserves_hard_bytes_to_file(programs, tmp_path, depth):
    out_file = tmp_path / f"hard-{depth}.txt"
    command = programs["commands"]["special_write"]
    result = subprocess.run(
        [*command, str(out_file), depth],
        cwd=programs["root"],
        env={},
        capture_output=True,
        timeout=20,
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, b"", b"")
    assert out_file.read_bytes() == expected_output(HARD_LINES, depth)


@pytest.mark.toolchain
@pytest.mark.parametrize("depth", ["truecolor", "256"])
def test_special_characters_print_exactly_on_terminal(programs, depth):
    command = programs["commands"]["special_print"]
    env = (
        {"TERM": "xterm-256color", "COLORTERM": "truecolor"}
        if depth == "truecolor"
        else {"TERM": "xterm-256color"}
    )
    actual = run_program(command, programs["root"], env, terminal=True)
    assert actual == (0, expected_output(HARD_LINES, depth), b"")


@pytest.mark.toolchain
@pytest.mark.skipif(not Path("/dev/full").exists(), reason="needs /dev/full")
@pytest.mark.parametrize("depth", ["truecolor", "256"])
def test_failed_logo_write_does_not_stop_the_program(programs, depth):
    # Unbuffered /dev/full fails with ENOSPC inside logo_write itself, and the
    # program checks that the write really failed before continuing.
    result = subprocess.run(
        [*programs["commands"]["write_full_c"], depth],
        cwd=programs["root"],
        env={},
        capture_output=True,
        timeout=20,
    )
    assert (result.returncode, result.stdout, result.stderr) == (
        0,
        b"after failed write\n",
        b"",
    )


@pytest.mark.toolchain
@pytest.mark.skipif(not Path("/dev/full").exists(), reason="needs /dev/full")
def test_logo_print_redirected_to_dev_full_does_not_stop_the_program(programs):
    # /dev/full is not a terminal: logo_print returns at its isatty check, so this
    # does not reach a failing write. That case is covered by logo_write above.
    with open("/dev/full", "wb") as full:
        assert not os.isatty(full.fileno())
        result = subprocess.run(
            programs["commands"]["print_c"],
            cwd=programs["root"],
            env={"PATH": os.environ["PATH"], "TERM": "xterm-256color"},
            stdout=full,
            stderr=subprocess.PIPE,
            timeout=20,
        )
    assert (result.returncode, result.stderr) == (0, b"")


@pytest.mark.toolchain
def test_closing_terminal_does_not_stop_synchronized_child(programs):
    # The child confirms isatty(stdout) and waits on a pipe. Closing the PTY master
    # on Linux makes a later isatty(stdout) false (so logo_print returns without
    # writing), while the direct logo_write(stdout) that follows reaches the failed
    # write itself. Either way the child must run past both calls and exit 0.
    master, slave = pty.openpty()
    read_fd, write_fd = os.pipe()
    process = None
    try:
        process = subprocess.Popen(
            [*programs["commands"]["closed_pty_c"], str(read_fd)],
            cwd=programs["root"],
            env={"PATH": os.environ["PATH"], "TERM": "xterm-256color"},
            stdin=subprocess.DEVNULL,
            stdout=slave,
            stderr=subprocess.PIPE,
            pass_fds=(read_fd,),
        )
        os.close(slave)
        slave = -1
        os.close(read_fd)
        read_fd = -1

        assert select.select([process.stderr], [], [], 10)[0]
        assert process.stderr.readline() == b"ready\n"

        os.close(master)
        master = -1
        os.write(write_fd, b"go")
        os.close(write_fd)
        write_fd = -1

        remaining = process.stderr.read()
        assert process.wait(timeout=10) == 0
        assert remaining == b"after logo\n"
    finally:
        for fd in (master, slave, read_fd, write_fd):
            if fd >= 0:
                os.close(fd)
        if process is not None and process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        if process is not None and process.stderr is not None:
            process.stderr.close()
