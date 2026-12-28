# ASCII logo

Generated with [logolith](https://github.com/alejandro-meza/logolith). This directory contains the colored logo as
an ES module for JavaScript, with its colors already resolved:

- `src/logo/index.js`: exports `lines`, `width` and `printLogo()`, plus the `Span` type (JSDoc typedef).
- `logo.txt`, if it was exported: only a readable reference of the art. The program does not read it, and the
  colors belong to this exact art: to change the logo, export it again with logolith instead
  of editing `logo.txt` or the table in `src/logo/index.js`.

## Usage

Call `printLogo()` once, at startup. The module only imports `node:process` from Node's
standard library and uses ES modules: in a plain Node project without a bundler, set
`"type": "module"` in `package.json`.

Minimum supported version: Node.js 20.

For a program in the root of the project, `main.js`:

```js
import { printLogo } from "./src/logo/index.js";

printLogo();
```

## Drawing it yourself

`lines` holds the lines from top to bottom; each line is a list of spans from left to right.
Joining the `text` of a line's spans gives the exact art of that line, trailing spaces
included. Each span also carries `rgb` (`[red, green, blue]`, 0-255) and `ansi256` (its closest
256-color index). `width` is the number of terminal columns that the art takes up.

```js
import process from "node:process";
import { lines } from "./src/logo/index.js";

for (const line of lines) {
  let row = "";
  for (const span of line) {
    const [r, g, b] = span.rgb;
    row += `\x1b[1;38;2;${r};${g};${b}m${span.text}`;
  }
  process.stdout.write(`${row}\x1b[0m\n`);
}
```

If you place text next to the logo, note that many fonts end with a line that only has spaces.
Skip it when drawing if it gets in the way: it is kept because the colors were calculated with it.

## When nothing is printed

`printLogo` writes in bold with 24-bit color when `COLORTERM` is `truecolor` or `24bit`, or
when `WT_SESSION` is not empty, and with the 256-color palette otherwise. Every line ends
with `ESC[0m` and a newline.

`printLogo` prints nothing and returns normally when:

- standard output is not a terminal (`process.stdout.isTTY` is false);
- `NO_COLOR` is not empty;
- `TERM` is `dumb`;
- `TERM` is empty or unset, and so are `WT_SESSION` and `TERM_PROGRAM`.

The classic Windows console sets none of `TERM`, `WT_SESSION` or `TERM_PROGRAM`, so it shows
no logo rather than raw escape codes. Windows Terminal can also open a program directly
without setting `WT_SESSION`; run it from a shell that sets `TERM` or `WT_SESSION` to see it.

## Generating it again

The exact command is at the top of `index.js`.
Run it from the project root after updating logolith, or with another font, mode or
colors to change the logo. It overwrites these files.
