"""The JavaScript and TypeScript logo modules, with their colors already resolved."""

from __future__ import annotations

from .scaffold import PROJECT_URL
from .spans import Span, width

_TARGETS = {
    False: ("src/logo/index.js", "JavaScript", "js", "JSDoc typedef"),
    True: ("src/logo/index.ts", "TypeScript", "ts", "interface"),
}

_FUNCTION = """
export function printLogo() {
  const { NO_COLOR, TERM, COLORTERM, WT_SESSION, TERM_PROGRAM } = process.env;
  // With no TERM, only a known terminal hint allows escape codes.
  const ansi = TERM ? TERM !== "dumb" : Boolean(WT_SESSION || TERM_PROGRAM);
  if (!process.stdout.isTTY || NO_COLOR || !ansi) return;
  const truecolor = COLORTERM === "truecolor" || COLORTERM === "24bit" || Boolean(WT_SESSION);
  let logo = "";
  for (const line of lines) {
    for (const { text, rgb, ansi256 } of line) {
      const color = truecolor ? `2;${rgb.join(";")}` : `5;${ansi256}`;
      logo += `\\x1b[1;38;${color}m${text}`;
    }
    logo += "\\x1b[0m\\n";
  }
  // A closed terminal is not a reason to stop the program.
  const ignore = () => {};
  process.stdout.once("error", ignore);
  process.stdout.write(logo, (error) => {
    if (!error) process.stdout.off("error", ignore);
  });
}
"""

_TYPESCRIPT_RUN = """The import ends in `.js` because that is the name of the compiled file. In a project that does
not compile TypeScript yet:

```bash
npm install --save-dev typescript @types/node
npx tsc --strict --module nodenext --target es2022 --types node --rootDir . --outDir build main.ts
cp package.json build/
node build/main.js
```

"""

README_TEMPLATE = r"""# ASCII logo

Generated with [logolith](__PROJECT_URL__). This directory contains the colored logo as
an ES module for __LANG__, with its colors already resolved:

- `__TARGET__`: exports `lines`, `width` and `printLogo()`, plus the `Span` type (__SPAN_KIND__).
- `logo.txt`, if it was exported: only a readable reference of the art. The program does not read it, and the
  colors belong to this exact art: to change the logo, export it again with logolith instead
  of editing `logo.txt` or the table in `__TARGET__`.

## Usage

Call `printLogo()` once, at startup. The module only imports `node:process` from Node's
standard library and uses ES modules: in a plain Node project without a bundler, set
`"type": "module"` in `package.json`.

Minimum supported version: Node.js 20__MIN_NOTE__.

For a program in the root of the project, __MAIN__:

```__FENCE__
import { printLogo } from "./src/logo/index.js";

printLogo();
```

__RUN__## Drawing it yourself

`lines` holds the lines from top to bottom; each line is a list of spans from left to right.
Joining the `text` of a line's spans gives the exact art of that line, trailing spaces
included. Each span also carries `rgb` (`[red, green, blue]`, 0-255) and `ansi256` (its closest
256-color index). `width` is the number of terminal columns that the art takes up.

```__FENCE__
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
"""


def _quote(text: str) -> str:
    """A double-quoted literal that keeps printable text and escapes the rest."""
    parts = ['"']
    for char in text:
        if char == '"':
            parts.append('\\"')
        elif char == "\\":
            parts.append("\\\\")
        elif not char.isprintable():
            code = ord(char)
            if code <= 0xFFFF:
                parts.append(f"\\u{code:04x}")
            else:
                parts.append(f"\\u{{{code:x}}}")
        else:
            parts.append(char)
    parts.append('"')
    return "".join(parts)


def _span(span: Span) -> str:
    red, green, blue = span.rgb
    return f'{{"text": {_quote(span.text)}, "rgb": [{red}, {green}, {blue}], "ansi256": {span.ansi256}}}'


def build_module(
    lines: list[list[Span]], *, mode: str, colors: list[str], typescript: bool = False
) -> str:
    """The complete `index.js` or `index.ts` source, from the spans `spans.split` resolved."""
    if typescript:
        span_type = (
            "export interface Span {\n"
            "  readonly text: string;\n"
            "  readonly rgb: readonly [number, number, number];\n"
            "  readonly ansi256: number;\n"
            "}"
        )
        declaration = "export const lines: readonly (readonly Span[])[] = ["
        function = _FUNCTION.replace("printLogo()", "printLogo(): void", 1)
    else:
        span_type = (
            "/** @typedef {{ readonly text: string, "
            "readonly rgb: readonly [number, number, number], "
            "readonly ansi256: number }} Span */"
        )
        declaration = (
            "/** @type {readonly (readonly Span[])[]} */\n"
            "// prettier-ignore\n"
            "export const lines = ["
        )
        function = _FUNCTION

    art = "\n".join("  [" + ", ".join(_span(span) for span in line) + "]," for line in lines)
    prettier_ignore = "// prettier-ignore\n" if typescript else ""
    return (
        f"// Generated with logolith: {PROJECT_URL}\n"
        'import process from "node:process";\n\n'
        f"{span_type}\n\n"
        f"/** Terminal columns that the art takes up. */\nexport const width = {width(lines)};\n\n"
        f"{prettier_ignore}{declaration}\n{art}\n];\n\n"
        f"{function}"
    )


def build_readme(typescript: bool = False) -> str:
    """The guide that goes with the module."""
    target, language, fence, span_kind = _TARGETS[typescript]
    min_note = ", with `@types/node` for type checking" if typescript else ""
    return (
        README_TEMPLATE.replace("__PROJECT_URL__", PROJECT_URL)
        .replace("__TARGET__", target)
        .replace("__LANG__", language)
        .replace("__FENCE__", fence)
        .replace("__SPAN_KIND__", span_kind)
        .replace("__MIN_NOTE__", min_note)
        .replace("__MAIN__", "`main.ts`" if typescript else "`main.js`")
        .replace("__RUN__", _TYPESCRIPT_RUN if typescript else "")
    )
