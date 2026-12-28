/* Generated with logolith: https://github.com/alejandro-meza/logolith */
/* Version 0.4.0. To install it: pipx install logolith==0.4.0
 * To generate this file again, run in Bash from the project root:
 *   logolith eject demo --format c --font smblock --mode diagonal \
 *       --colors '#ea580c,#b3497c,#7c3aed' -o tests/fixtures/eject/c_diagonal/logo.h \
 *       --readme-out tests/fixtures/eject/c_diagonal/README.md
 */
#ifndef LOGO_H
#define LOGO_H

#include <stdio.h>

#ifdef __cplusplus
extern "C" {
#endif

#define LOGO_WIDTH 13
#define LOGO_LINE_COUNT 4

typedef struct {
    const char *text;
    unsigned char rgb[3];
    unsigned char ansi256;
} logo_span;

typedef struct {
    const logo_span *spans;
    size_t count;
} logo_line;

extern const logo_line logo_lines[4];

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

static const logo_span logo_line_0[] = {
    {" ", {234, 88, 12}, 166},
    {" ", {227, 86, 27}, 166},
    {"\342\226\214", {219, 84, 42}, 166},
    {" ", {212, 82, 57}, 167},
    {" ", {205, 80, 72}, 167},
    {" ", {197, 78, 87}, 167},
    {" ", {190, 76, 102}, 131},
    {" ", {183, 74, 117}, 132},
    {" ", {175, 72, 132}, 132},
    {" ", {168, 70, 147}, 132},
    {" ", {161, 68, 162}, 133},
    {" ", {153, 66, 177}, 97},
    {" ", {146, 64, 192}, 97}
};

static const logo_span logo_line_1[] = {
    {"\342\226\236", {227, 86, 27}, 166},
    {"\342\226\200", {219, 84, 42}, 166},
    {"\342\226\214", {212, 82, 57}, 167},
    {"\342\226\236", {205, 80, 72}, 167},
    {"\342\226\200", {197, 78, 87}, 167},
    {"\342\226\226", {190, 76, 102}, 131},
    {"\342\226\233", {183, 74, 117}, 132},
    {"\342\226\232", {175, 72, 132}, 132},
    {"\342\226\200", {168, 70, 147}, 132},
    {"\342\226\226", {161, 68, 162}, 133},
    {"\342\226\236", {153, 66, 177}, 97},
    {"\342\226\200", {146, 64, 192}, 97},
    {"\342\226\226", {139, 62, 207}, 98}
};

static const logo_span logo_line_2[] = {
    {"\342\226\214", {219, 84, 42}, 166},
    {" ", {212, 82, 57}, 167},
    {"\342\226\214", {205, 80, 72}, 167},
    {"\342\226\233", {197, 78, 87}, 167},
    {"\342\226\200", {190, 76, 102}, 131},
    {" ", {183, 74, 117}, 132},
    {"\342\226\214", {175, 72, 132}, 132},
    {"\342\226\220", {168, 70, 147}, 132},
    {" ", {161, 68, 162}, 133},
    {"\342\226\214", {153, 66, 177}, 97},
    {"\342\226\214", {146, 64, 192}, 97},
    {" ", {139, 62, 207}, 98},
    {"\342\226\214", {131, 60, 222}, 98}
};

static const logo_span logo_line_3[] = {
    {"\342\226\235", {212, 82, 57}, 167},
    {"\342\226\200", {205, 80, 72}, 167},
    {"\342\226\230", {197, 78, 87}, 167},
    {"\342\226\235", {190, 76, 102}, 131},
    {"\342\226\200", {183, 74, 117}, 132},
    {"\342\226\230", {175, 72, 132}, 132},
    {"\342\226\230", {168, 70, 147}, 132},
    {"\342\226\235", {161, 68, 162}, 133},
    {" ", {153, 66, 177}, 97},
    {"\342\226\230", {146, 64, 192}, 97},
    {"\342\226\235", {139, 62, 207}, 98},
    {"\342\226\200", {131, 60, 222}, 98},
    {" ", {124, 58, 237}, 99}
};

const logo_line logo_lines[4] = {
    {logo_line_0, sizeof(logo_line_0) / sizeof(logo_line_0[0])},
    {logo_line_1, sizeof(logo_line_1) / sizeof(logo_line_1[0])},
    {logo_line_2, sizeof(logo_line_2) / sizeof(logo_line_2[0])},
    {logo_line_3, sizeof(logo_line_3) / sizeof(logo_line_3[0])}
};

#if defined(__GNUC__) || defined(__clang__)
#pragma GCC diagnostic pop
#endif

void logo_write(FILE *logo_out, int logo_truecolor) {
    size_t logo_i, logo_j;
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
    }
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
