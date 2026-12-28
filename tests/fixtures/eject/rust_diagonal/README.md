# ASCII logo

Generated with [logolith](https://github.com/alejandro-meza/logolith). This directory contains:

- `src/logo/mod.rs`: the colored art and `print_logo()`, using only the Rust standard library.
- `src/logo/logo.txt`, if it was exported: the plain art, for reference.
- `src/logo/README.md`: this guide.

## Using the logo

Put `mod.rs` at `src/logo/mod.rs` and the complete program below at `src/main.rs`,
then run `cargo run`:

```rust
mod logo;

fn main() {
    logo::print_logo();
}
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

fn main() {
    for line in logo::LINES {
        for span in *line {
            let (r, g, b) = span.rgb;
            print!("\x1b[1;38;2;{r};{g};{b}m{}", span.text);
        }
        println!("\x1b[0m");
    }
}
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

## Generating it again

The exact command is at the top of `mod.rs`.
Run it from the project root after updating logolith, or with another font, mode or
colors to change the logo. It overwrites these files.
