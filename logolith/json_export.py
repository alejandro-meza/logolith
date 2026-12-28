"""The colored art as JSON, for the languages without an export of their own."""

from __future__ import annotations

import json

from .scaffold import PROJECT_URL
from .spans import Span, width

#: Increases only when a field is removed or changes its meaning.
FORMAT_VERSION = 1

README_TEMPLATE = """# ASCII logo

Generated with [logolith]({project_url}). This directory contains the colored art as JSON,
for programs in any language. If there is a `logo.txt`, it is only a readable reference: the
colors belong to this exact art, so export the logo again instead of editing it.

## Fields

- `logolith`, `install` and `command`: the version that generated this file, how to install it,
  and the exact command.
- `version`: the version of this format, `{version}`. New fields do not change it.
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
"""


def build_module(lines: list[list[Span]], *, mode: str, colors: list[str]) -> str:
    """The complete JSON document, with one line of text per line of art."""
    header = {
        "version": FORMAT_VERSION,
        "generator": PROJECT_URL,
        "mode": mode,
        "colors": colors,
        "width": width(lines),
    }
    fields = [
        f"  {json.dumps(key)}: {json.dumps(value, ensure_ascii=False)}"
        for key, value in header.items()
    ]
    art = [
        "    " + json.dumps([span._asdict() for span in line], ensure_ascii=False) for line in lines
    ]
    fields.append('  "lines": [\n' + ",\n".join(art) + "\n  ]")
    return "{\n" + ",\n".join(fields) + "\n}\n"


def build_readme() -> str:
    """The guide that goes with the document."""
    return README_TEMPLATE.format(project_url=PROJECT_URL, version=FORMAT_VERSION)
