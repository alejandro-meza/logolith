"""Generate the Rust module and the guide that live in the target project's logo directory.

As in Bash, the colors are resolved here and written next to the text, so the module
only formats escape sequences and never computes a gradient of its own.
"""

from __future__ import annotations

from .scaffold import PROJECT_URL
from .spans import Span, width

MODULE_TEMPLATE = r"""// Generated with logolith: {project_url}
//! Logo in "{mode}" mode with stops {stops}, with its colors already resolved.

#![allow(dead_code)]

use std::io::{{IsTerminal, Write}};

/// Consecutive characters that share a color.
pub struct Span {{
    pub text: &'static str,
    /// 24-bit color.
    pub rgb: (u8, u8, u8),
    /// Closest color of the 256-color palette.
    pub ansi256: u8,
}}

/// Terminal columns that the art takes up.
pub const WIDTH: usize = {width};

/// The colored art, one slice of spans per line. Draw it bold.
#[rustfmt::skip]
pub const LINES: &[&[Span]] = &[
{table}
];

/// Print the logo in bold, or nothing when standard output is not a color terminal.
///
/// Uses 24-bit color when `COLORTERM` is `truecolor` or `24bit` or `WT_SESSION` is
/// not empty, and the 256-color palette otherwise. Ignores write errors so a closed
/// terminal never stops the program.
pub fn print_logo() {{
    let var = |name: &str| std::env::var_os(name).unwrap_or_default();
    let mut out = std::io::stdout().lock();
    let term = var("TERM");
    if !out.is_terminal()
        || !var("NO_COLOR").is_empty()
        || term == "dumb"
        || (term.is_empty() && var("WT_SESSION").is_empty() && var("TERM_PROGRAM").is_empty())
    {{
        return;
    }}
    let colorterm = var("COLORTERM");
    let truecolor =
        colorterm == "truecolor" || colorterm == "24bit" || !var("WT_SESSION").is_empty();
    let mut logo = String::new();
    for line in LINES {{
        for span in *line {{
            let (r, g, b) = span.rgb;
            if truecolor {{
                logo.push_str(&format!("\x1b[1;38;2;{{r}};{{g}};{{b}}m{{}}", span.text));
            }} else {{
                logo.push_str(&format!("\x1b[1;38;5;{{}}m{{}}", span.ansi256, span.text));
            }}
        }}
        logo.push_str("\x1b[0m\n");
    }}
    let _ = out.write_all(logo.as_bytes());
}}
"""

README_TEMPLATE = """# ASCII logo

Generated with [logolith]({project_url}). This directory contains:

- `src/logo/mod.rs`: the colored art and `print_logo()`, using only the Rust standard library.
- `src/logo/logo.txt`, if it was exported: the plain art, for reference.
- `src/logo/README.md`: this guide.

## Using the logo

Put `mod.rs` at `src/logo/mod.rs` and the complete program below at `src/main.rs`,
then run `cargo run`:

```rust
mod logo;

fn main() {{
    logo::print_logo();
}}
```

`print_logo` uses 24-bit color when `COLORTERM` is `truecolor` or `24bit`, or when
`WT_SESSION` is not empty, and the 256-color palette otherwise. Every line ends with
a style reset. It uses no `unsafe` and needs no dependencies.

## Drawing it yourself

`LINES` holds one slice of `Span` per line, and each span has `text`, `rgb` (`(u8, u8, u8)`)
and `ansi256` (`u8`). `WIDTH` is the number of terminal columns that the art takes up.
The module carries `#![allow(dead_code)]`, so using only `LINES` or only `print_logo`
compiles without warnings. To draw the art with your own escapes or renderer:

```rust
mod logo;

fn main() {{
    for line in logo::LINES {{
        for span in *line {{
            let (r, g, b) = span.rgb;
            print!("\\x1b[1;38;2;{{r}};{{g}};{{b}}m{{}}", span.text);
        }}
        println!("\\x1b[0m");
    }}
}}
```

If you place text next to the logo, note that many fonts end with a line that only has spaces.
Skip it when drawing if it gets in the way: it is kept because the colors were calculated with it.

## Reference file and updates

`logo.txt` is only a readable reference: the module never reads it. The colors belong
to the exact art and mode exported together, so editing it changes nothing in the program.
To change the logo, its font, colors or mode, run `logolith eject`
again instead of editing the art by hand.

## Minimum version and output rules

Requires Rust 1.70 or later (for `std::io::IsTerminal`), in edition 2018, 2021 or 2024.

`print_logo` prints nothing when:

- standard output is not a terminal (for example, a pipe or a redirected file);
- `NO_COLOR` is not empty;
- `TERM` is `dumb`;
- `TERM` is empty or unset, and so are `WT_SESSION` and `TERM_PROGRAM`.

The classic Windows console sets none of `TERM`, `WT_SESSION` or `TERM_PROGRAM`, so it
shows no logo rather than raw escape codes. Windows Terminal sets `WT_SESSION` in most
sessions, and terminals such as VS Code's set `TERM_PROGRAM` when `TERM` is missing.
"""


def _literal(text: str) -> str:
    """A Rust string literal, escaping quotes, backslashes and non-printable characters.

    Bidirectional controls and other format characters fail `isprintable`, which keeps
    rustc from rejecting the literal over invisible direction overrides.
    """
    parts = []
    for char in text:
        if char in '\\"':
            parts.append("\\" + char)
        elif char.isprintable():
            parts.append(char)
        else:
            parts.append(f"\\u{{{ord(char):x}}}")
    return '"' + "".join(parts) + '"'


def build_module(lines: list[list[Span]], *, mode: str, colors: list[str]) -> str:
    """The complete `src/logo/mod.rs` file, ending in a single newline."""
    rows = []
    for line in lines:
        spans = [
            f"        Span {{ text: {_literal(span.text)}, rgb: ({span.rgb[0]}, {span.rgb[1]}, "
            f"{span.rgb[2]}), ansi256: {span.ansi256} }},"
            for span in line
        ]
        rows.append("    &[\n" + "\n".join(spans) + "\n    ]," if spans else "    &[],")
    return MODULE_TEMPLATE.format(
        project_url=PROJECT_URL,
        mode=mode,
        stops=", ".join(colors),
        width=width(lines),
        table="\n".join(rows),
    )


def build_readme() -> str:
    """The integration guide that goes with the module."""
    return README_TEMPLATE.format(project_url=PROJECT_URL)
