# ASCII logo

Generated with [logolith](https://github.com/alejandro-meza/logolith). This directory contains the colored art as a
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

## Generating it again

The exact command is at the top of `logo.h`.
Run it from the project root after updating logolith, or with another font, mode or
colors to change the logo. It overwrites these files.
