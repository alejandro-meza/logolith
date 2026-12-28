// Generated with logolith: https://github.com/alejandro-meza/logolith
// Version 0.4.0. To install it: pipx install logolith==0.4.0
// To generate this file again, run in Bash from the project root:
//   logolith eject demo --format rust --font smblock --mode diagonal \
//       --colors '#ea580c,#b3497c,#7c3aed' -o tests/fixtures/eject/rust_diagonal/mod.rs \
//       --readme-out tests/fixtures/eject/rust_diagonal/README.md
//! Logo in "diagonal" mode with stops #ea580c, #b3497c, #7c3aed, with its colors already resolved.

#![allow(dead_code)]

use std::io::{IsTerminal, Write};

/// Consecutive characters that share a color.
pub struct Span {
    pub text: &'static str,
    /// 24-bit color.
    pub rgb: (u8, u8, u8),
    /// Closest color of the 256-color palette.
    pub ansi256: u8,
}

/// Terminal columns that the art takes up.
pub const WIDTH: usize = 13;

/// The colored art, one slice of spans per line. Draw it bold.
#[rustfmt::skip]
pub const LINES: &[&[Span]] = &[
    &[
        Span { text: " ", rgb: (234, 88, 12), ansi256: 166 },
        Span { text: " ", rgb: (227, 86, 27), ansi256: 166 },
        Span { text: "▌", rgb: (219, 84, 42), ansi256: 166 },
        Span { text: " ", rgb: (212, 82, 57), ansi256: 167 },
        Span { text: " ", rgb: (205, 80, 72), ansi256: 167 },
        Span { text: " ", rgb: (197, 78, 87), ansi256: 167 },
        Span { text: " ", rgb: (190, 76, 102), ansi256: 131 },
        Span { text: " ", rgb: (183, 74, 117), ansi256: 132 },
        Span { text: " ", rgb: (175, 72, 132), ansi256: 132 },
        Span { text: " ", rgb: (168, 70, 147), ansi256: 132 },
        Span { text: " ", rgb: (161, 68, 162), ansi256: 133 },
        Span { text: " ", rgb: (153, 66, 177), ansi256: 97 },
        Span { text: " ", rgb: (146, 64, 192), ansi256: 97 },
    ],
    &[
        Span { text: "▞", rgb: (227, 86, 27), ansi256: 166 },
        Span { text: "▀", rgb: (219, 84, 42), ansi256: 166 },
        Span { text: "▌", rgb: (212, 82, 57), ansi256: 167 },
        Span { text: "▞", rgb: (205, 80, 72), ansi256: 167 },
        Span { text: "▀", rgb: (197, 78, 87), ansi256: 167 },
        Span { text: "▖", rgb: (190, 76, 102), ansi256: 131 },
        Span { text: "▛", rgb: (183, 74, 117), ansi256: 132 },
        Span { text: "▚", rgb: (175, 72, 132), ansi256: 132 },
        Span { text: "▀", rgb: (168, 70, 147), ansi256: 132 },
        Span { text: "▖", rgb: (161, 68, 162), ansi256: 133 },
        Span { text: "▞", rgb: (153, 66, 177), ansi256: 97 },
        Span { text: "▀", rgb: (146, 64, 192), ansi256: 97 },
        Span { text: "▖", rgb: (139, 62, 207), ansi256: 98 },
    ],
    &[
        Span { text: "▌", rgb: (219, 84, 42), ansi256: 166 },
        Span { text: " ", rgb: (212, 82, 57), ansi256: 167 },
        Span { text: "▌", rgb: (205, 80, 72), ansi256: 167 },
        Span { text: "▛", rgb: (197, 78, 87), ansi256: 167 },
        Span { text: "▀", rgb: (190, 76, 102), ansi256: 131 },
        Span { text: " ", rgb: (183, 74, 117), ansi256: 132 },
        Span { text: "▌", rgb: (175, 72, 132), ansi256: 132 },
        Span { text: "▐", rgb: (168, 70, 147), ansi256: 132 },
        Span { text: " ", rgb: (161, 68, 162), ansi256: 133 },
        Span { text: "▌", rgb: (153, 66, 177), ansi256: 97 },
        Span { text: "▌", rgb: (146, 64, 192), ansi256: 97 },
        Span { text: " ", rgb: (139, 62, 207), ansi256: 98 },
        Span { text: "▌", rgb: (131, 60, 222), ansi256: 98 },
    ],
    &[
        Span { text: "▝", rgb: (212, 82, 57), ansi256: 167 },
        Span { text: "▀", rgb: (205, 80, 72), ansi256: 167 },
        Span { text: "▘", rgb: (197, 78, 87), ansi256: 167 },
        Span { text: "▝", rgb: (190, 76, 102), ansi256: 131 },
        Span { text: "▀", rgb: (183, 74, 117), ansi256: 132 },
        Span { text: "▘", rgb: (175, 72, 132), ansi256: 132 },
        Span { text: "▘", rgb: (168, 70, 147), ansi256: 132 },
        Span { text: "▝", rgb: (161, 68, 162), ansi256: 133 },
        Span { text: " ", rgb: (153, 66, 177), ansi256: 97 },
        Span { text: "▘", rgb: (146, 64, 192), ansi256: 97 },
        Span { text: "▝", rgb: (139, 62, 207), ansi256: 98 },
        Span { text: "▀", rgb: (131, 60, 222), ansi256: 98 },
        Span { text: " ", rgb: (124, 58, 237), ansi256: 99 },
    ],
];

/// Print the logo in bold, or nothing when standard output is not a color terminal.
///
/// Uses 24-bit color when `COLORTERM` is `truecolor` or `24bit` or `WT_SESSION` is
/// not empty, and the 256-color palette otherwise. Ignores write errors so a closed
/// terminal never stops the program.
pub fn print_logo() {
    let var = |name: &str| std::env::var_os(name).unwrap_or_default();
    let mut out = std::io::stdout().lock();
    let term = var("TERM");
    if !out.is_terminal()
        || !var("NO_COLOR").is_empty()
        || term == "dumb"
        || (term.is_empty() && var("WT_SESSION").is_empty() && var("TERM_PROGRAM").is_empty())
    {
        return;
    }
    let colorterm = var("COLORTERM");
    let truecolor =
        colorterm == "truecolor" || colorterm == "24bit" || !var("WT_SESSION").is_empty();
    let mut logo = String::new();
    for line in LINES {
        for span in *line {
            let (r, g, b) = span.rgb;
            if truecolor {
                logo.push_str(&format!("\x1b[1;38;2;{r};{g};{b}m{}", span.text));
            } else {
                logo.push_str(&format!("\x1b[1;38;5;{}m{}", span.ansi256, span.text));
            }
        }
        logo.push_str("\x1b[0m\n");
    }
    let _ = out.write_all(logo.as_bytes());
}
