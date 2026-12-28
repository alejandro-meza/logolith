# ASCII logo

Generated with [logolith](https://github.com/alejandro-meza/logolith). This directory contains the colored art as JSON,
for programs in any language. If there is a `logo.txt`, it is only a readable reference: the
colors belong to this exact art, so export the logo again instead of editing it.

## Fields

- `logolith`, `install` and `command`: the version that generated this file, how to install it,
  and the exact command.
- `version`: the version of this format, `1`. New fields do not change it.
- `generator`: the URL of logolith.
- `mode` and `colors`: the gradient mode and the color stops it was made with.
- `width`: the terminal columns that the art takes up.
- `lines`: the lines of the art, from top to bottom. Each line is a list of spans, from left to
  right:
  - `text`: consecutive characters that share a color. Keep the trailing spaces.
  - `rgb`: the 24-bit color, as `[red, green, blue]`.
  - `ansi256`: the closest color of the 256-color palette.

## Printing it

For each line, write every span in bold with its color, then reset the style and end the line:

- 24-bit color: `ESC[1;38;2;<red>;<green>;<blue>m<text>`
- 256 colors: `ESC[1;38;5;<ansi256>m<text>`
- end of the line: `ESC[0m`

If you place text next to the logo, note that many fonts end with a line that only has spaces.
Skip it when drawing if it gets in the way: it is kept because the colors were calculated with it.

Use 24-bit color when `COLORTERM` is `truecolor` or `24bit`, or when `WT_SESSION` is not empty.
Print the logo once, at startup, and print nothing when:

- standard output is not a terminal;
- `NO_COLOR` is not empty;
- `TERM` is `dumb`;
- `TERM` is empty or unset, and so are `WT_SESSION` and `TERM_PROGRAM`.

## Generating it again

The exact command is in the `command` field of `logo.json`.
Run it from the project root after updating logolith, or with another font, mode or
colors to change the logo. It overwrites these files.
