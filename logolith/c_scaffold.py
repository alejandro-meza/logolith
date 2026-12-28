"""The single-header C/C++ library and its guide that `eject --format c` writes."""

from __future__ import annotations

import re

from .scaffold import PROJECT_URL
from .spans import Span, width

#: C99 only guarantees string literals of up to 4095 characters. Keep the source
#: of each adjacent piece (including its surrounding quotes) under that limit.
_MAX_PIECE = 4090

HEADER_TEMPLATE = r"""/* Generated with logolith: __PROJECT_URL__ */
#ifndef LOGO_H
#define LOGO_H

#include <stdio.h>

#ifdef __cplusplus
extern "C" {
#endif

#define LOGO_WIDTH __WIDTH__
#define LOGO_LINE_COUNT __LINE_COUNT__

typedef struct {
    const char *text;
    unsigned char rgb[3];
    unsigned char ansi256;
} logo_span;

typedef struct {
    const logo_span *spans;
    size_t count;
} logo_line;

extern const logo_line logo_lines[__ARRAY_SIZE__];

/* Write the logo to out in bold: 24-bit color if truecolor is nonzero, 256 otherwise. */
void logo_write(FILE *out, int truecolor);

/* Print the logo to standard output when it is a terminal and the environment allows it.
 * Define LOGO_NO_TERMINAL to leave it out, with the system headers it needs. */
#ifndef LOGO_NO_TERMINAL
void logo_print(void);
#endif

#ifdef __cplusplus
}
#endif

#endif /* LOGO_H */

#ifdef LOGO_IMPLEMENTATION
#ifndef LOGO_H_IMPLEMENTATION
#define LOGO_H_IMPLEMENTATION

#ifndef LOGO_NO_TERMINAL
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#define LOGO_UNDEF_LEAN
#endif
#ifndef NOMINMAX
#define NOMINMAX
#define LOGO_UNDEF_NOMINMAX
#endif
#include <windows.h>
#ifdef LOGO_UNDEF_LEAN
#undef LOGO_UNDEF_LEAN
#undef WIN32_LEAN_AND_MEAN
#endif
#ifdef LOGO_UNDEF_NOMINMAX
#undef LOGO_UNDEF_NOMINMAX
#undef NOMINMAX
#endif
#else
#include <unistd.h>
#endif
#endif /* LOGO_NO_TERMINAL */

#ifdef _MSC_VER
#pragma warning(push)
#pragma warning(disable : 4996)
#endif

#if defined(__GNUC__) || defined(__clang__)
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Woverlength-strings"
#endif

__TABLES__

#if defined(__GNUC__) || defined(__clang__)
#pragma GCC diagnostic pop
#endif

void logo_write(FILE *logo_out, int logo_truecolor) {
__WRITE_BODY__
}

#ifndef LOGO_NO_TERMINAL
static int logo_env_set(const char *logo_name) {
    const char *logo_value = getenv(logo_name);
    return logo_value != NULL && logo_value[0] != '\0';
}

static int logo_env_equals(const char *logo_name, const char *logo_wanted) {
    const char *logo_value = getenv(logo_name);
    return logo_value != NULL && strcmp(logo_value, logo_wanted) == 0;
}

static int logo_stdout_is_terminal(void) {
#ifdef _WIN32
    DWORD logo_mode;
    return GetConsoleMode(GetStdHandle(STD_OUTPUT_HANDLE), &logo_mode) != 0;
#else
    return isatty(1) != 0;
#endif
}

static int logo_use_truecolor(void) {
    if (logo_env_equals("COLORTERM", "truecolor") || logo_env_equals("COLORTERM", "24bit")) {
        return 1;
    }
    return logo_env_set("WT_SESSION");
}

void logo_print(void) {
    const char *logo_term = getenv("TERM");
    if (!logo_stdout_is_terminal() || logo_env_set("NO_COLOR")) {
        return;
    }
    if (logo_term != NULL && strcmp(logo_term, "dumb") == 0) {
        return;
    }
    if ((logo_term == NULL || logo_term[0] == '\0') && !logo_env_set("WT_SESSION") &&
        !logo_env_set("TERM_PROGRAM")) {
        return;
    }
#ifdef _WIN32
    {
        HANDLE logo_console = GetStdHandle(STD_OUTPUT_HANDLE);
        DWORD logo_mode = 0;
        UINT logo_cp = GetConsoleOutputCP();
        /* 0x0004 is ENABLE_VIRTUAL_TERMINAL_PROCESSING, missing in old SDKs. */
        if (!GetConsoleMode(logo_console, &logo_mode) ||
            !SetConsoleMode(logo_console, logo_mode | 0x0004u)) {
            return;
        }
        /* What the program wrote before belongs to the previous code page. */
        (void)fflush(stdout);
        if (logo_cp == 0 || !SetConsoleOutputCP(65001u)) {
            logo_cp = 0;
        }
        logo_write(stdout, logo_use_truecolor());
        (void)fflush(stdout);
        if (logo_cp != 0) {
            (void)SetConsoleOutputCP(logo_cp);
        }
        (void)SetConsoleMode(logo_console, logo_mode);
    }
#else
    logo_write(stdout, logo_use_truecolor());
    (void)fflush(stdout);
#endif
}
#endif /* LOGO_NO_TERMINAL */

#ifdef _MSC_VER
#pragma warning(pop)
#endif

#endif /* LOGO_H_IMPLEMENTATION */
#endif /* LOGO_IMPLEMENTATION */
"""

README_TEMPLATE = r"""# ASCII logo

Generated with [logolith]({project_url}). This directory contains the colored art as a
single header for both C and C++, with its colors already resolved and using only the
standard library:

- `logo.h`: provides `logo_lines`, `LOGO_WIDTH`, `LOGO_LINE_COUNT`, `logo_write()` and
  `logo_print()`. Its suggested path is `src/logo.h`. The same file serves C and C++
  programs, with `extern "C"` handled inside.
- `logo.txt`, if it was exported: only a readable reference. The program never reads it:
  the colors belong to this exact art, so export the logo again to change it instead of
  editing `logo.txt`.

## Printing the logo

Define `LOGO_IMPLEMENTATION` in exactly one `.c` or `.cpp` file of your program, before
including `logo.h`, and call `logo_print()`. Other source files can include `logo.h`
without defining `LOGO_IMPLEMENTATION` to get the declarations and the data, so do not
pass `-DLOGO_IMPLEMENTATION` to the compiler for every file.

Put `logo.h` at `src/logo.h` and save this complete program as `main.c` (or `main.cpp`):

```c
#define LOGO_IMPLEMENTATION
#include "logo.h"

int main(void) {
    logo_print();
    return 0;
}
```

Build it from the project root with `cc -std=c99 -Wall -Wextra -Isrc main.c -o myapp` (or
`c++ -std=c++11 -Wall -Wextra -Isrc main.cpp -o myapp` for C++). Strict ISO C modes work
too: it compiles cleanly as `-std=c99` or `-std=c11` with `-pedantic` and warnings treated
as errors, with GCC, Clang or MSVC, and needs no libraries beyond the standard one.

Requires C99 or later (use `/std:c11` with MSVC) or C++11 or later.

`logo_print()` writes every span in bold and resets the style at the end of each line. It
uses 24-bit color when `COLORTERM` is `truecolor` or `24bit`, or when `WT_SESSION` is not
empty, and the 256-color palette otherwise. It ignores write errors and never interrupts
the program. In C++, flush `std::cout` before calling it if you turned off its
synchronization with C streams. It prints nothing when:

- standard output is not a terminal (a pipe or a redirected file);
- `NO_COLOR` is not empty;
- `TERM` is `dumb`;
- `TERM` is empty or unset and so are `WT_SESSION` and `TERM_PROGRAM`.

The classic Windows console sets none of `TERM`, `WT_SESSION` or `TERM_PROGRAM`, so it
shows no logo instead of raw escape codes. Windows Terminal sets `WT_SESSION`, and
terminals such as VS Code's set `TERM_PROGRAM` when `TERM` is missing. On Windows, when
`logo_print()` does print, it switches the console to UTF-8 and to escape sequences, and
restores its previous state afterwards.

For firmware or a serial console without environment variables, or to write to any open
`FILE *` without checking a terminal, call `logo_write(out, truecolor)`. It writes the
logo to `out` unconditionally: 24-bit color when `truecolor` is nonzero and 256-color
palette when it is zero, with a reset and newline after each line. For example,
`logo_write(stream, 0)` writes the 256-color logo to a serial `FILE *` stream. If the system has
no terminals or environment variables, define `LOGO_NO_TERMINAL` for every file that includes
`logo.h`: `logo_print()` and the system headers it needs are left out, and only `<stdio.h>`
remains.

## Drawing the data by hand

If your program already draws to the terminal, use `logo_lines` instead of `logo_print()`.
`LOGO_LINE_COUNT` is the number of lines. Each line is a `logo_line` with `spans` and
`count`; each span has `text` (keep its trailing spaces), `rgb` (three bytes: red, green,
blue) and `ansi256` (256-color palette index). `LOGO_WIDTH` is the number of terminal
columns that the art takes up, counting two for double-width characters.

If you place text next to the logo, note that many fonts end with a line that only has
spaces. Skip it when drawing if it gets in the way: it is kept because the colors were
calculated with it.

The program below draws with 24-bit color escapes directly, without checking the terminal
or the environment. For a 256-color terminal, print `\033[1;38;5;` with `ansi256` and `m`
instead of the 24-bit sequence.

```c
#define LOGO_IMPLEMENTATION
#include "logo.h"

int main(void) {
    size_t i, j;
    for (i = 0; i < (size_t)LOGO_LINE_COUNT; i++) {
        for (j = 0; j < logo_lines[i].count; j++) {
            const logo_span *span = &logo_lines[i].spans[j];
            printf("\033[1;38;2;%d;%d;%dm%s", (int)span->rgb[0], (int)span->rgb[1],
                   (int)span->rgb[2], span->text);
        }
        printf("\033[0m\n");
    }
    return 0;
}
```
"""


def _escaped_pieces(text: str) -> str:
    """`text` as adjacent C string literals: printable ASCII except '?' directly,
    everything else as three-digit octal UTF-8 bytes (MSVC source charset independent)."""
    tokens: list[str] = []
    for char in text:
        code = ord(char)
        if char == '"':
            tokens.append('\\"')
        elif char == "\\":
            tokens.append("\\\\")
        elif char == "?":
            tokens.append("\\?")
        elif 0x20 <= code <= 0x7E:
            tokens.append(char)
        else:
            tokens.extend(f"\\{byte:03o}" for byte in char.encode("utf-8"))

    pieces: list[str] = []
    current = ""
    for token in tokens:
        if len(current) + len(token) > _MAX_PIECE:
            pieces.append(current)
            current = ""
        current += token
    pieces.append(current)
    return "\n     ".join(f'"{piece}"' for piece in pieces)


def _line_comment(text: str) -> str:
    """A readable copy of an art line above its array, only when nothing in it can
    break the comment, continue a line, trigger a trigraph warning or trip MSVC C4819."""
    safe = (
        bool(text)
        and text.isascii()
        and text.isprintable()
        and "/*" not in text
        and "*/" not in text
        and not text.endswith("\\")
        and "??" not in text
    )
    return f"/* {text} */\n" if safe else ""


def _tables(lines: list[list[Span]]) -> str:
    parts: list[str] = []
    entries: list[str] = []
    for index, line in enumerate(lines):
        if line:
            spans = ",\n".join(
                "    {"
                + _escaped_pieces(span.text)
                + f", {{{span.rgb[0]}, {span.rgb[1]}, {span.rgb[2]}}}, {span.ansi256}}}"
                for span in line
            )
            comment = _line_comment("".join(span.text for span in line))
            parts.append(f"{comment}static const logo_span logo_line_{index}[] = {{\n{spans}\n}};")
            entries.append(
                f"    {{logo_line_{index}, sizeof(logo_line_{index}) / sizeof(logo_line_{index}[0])}}"
            )
        else:
            entries.append("    {NULL, 0}")
    if not lines:
        entries.append("    {NULL, 0}")
    parts.append(
        f"const logo_line logo_lines[{max(1, len(lines))}] = {{\n" + ",\n".join(entries) + "\n};"
    )
    return "\n\n".join(parts)


WRITE_LOOP = r"""    size_t logo_i, logo_j;
    for (logo_i = 0; logo_i < (size_t)LOGO_LINE_COUNT; logo_i++) {
        for (logo_j = 0; logo_j < logo_lines[logo_i].count; logo_j++) {
            const logo_span *logo_p = &logo_lines[logo_i].spans[logo_j];
            if (logo_truecolor) {
                (void)fprintf(logo_out, "\033[1;38;2;%d;%d;%dm%s", (int)logo_p->rgb[0],
                              (int)logo_p->rgb[1], (int)logo_p->rgb[2], logo_p->text);
            } else {
                (void)fprintf(logo_out, "\033[1;38;5;%dm%s", (int)logo_p->ansi256, logo_p->text);
            }
        }
        (void)fputs("\033[0m\n", logo_out);
    }"""


def build_module(lines: list[list[Span]], *, mode: str, colors: list[str]) -> str:
    """The complete `logo.h`, shared by C and C++ (the implementation under `LOGO_IMPLEMENTATION`)."""
    body = WRITE_LOOP if lines else "    (void)logo_out;\n    (void)logo_truecolor;"
    values = {
        "PROJECT_URL": PROJECT_URL,
        "WIDTH": str(width(lines)),
        "LINE_COUNT": str(len(lines)),
        "ARRAY_SIZE": str(max(1, len(lines))),
        "TABLES": _tables(lines),
        "WRITE_BODY": body,
    }
    # In one pass: the art may contain the text of a placeholder.
    return re.sub(f"__({'|'.join(values)})__", lambda match: values[match[1]], HEADER_TEMPLATE)


def build_readme() -> str:
    """The integration guide that goes with `logo.h`."""
    return README_TEMPLATE.replace("{project_url}", PROJECT_URL)
