"""Generate the Bash script and the guide that live in the target project's logo directory.

Bash cannot embed the coloring source the way `scaffold` does for Python, and porting
the gradient would create a second algorithm that could drift from the sample sheet.
So the colors are resolved here, with `colorize`, and the script only picks one per line.
"""

from __future__ import annotations

from rich.color import Color, ColorSystem

from . import colorize
from .i18n import t
from .scaffold import PROJECT_URL

#: The only mode with a single color per line. The others color each character, and
#: Bash slices strings by bytes or by characters depending on the locale.
MODE = "vertical"

SCRIPT_TEMPLATE = """\
# Generated with logolith: {project_url}
# shellcheck shell=bash
#
# Source this file and call print_logo once, at startup.
# The art is read from logo.txt, in the same directory as this file.

# Resolved while sourcing: the caller may change directory before printing.
_logolith_dir="$(CDPATH='' cd -- "$(dirname -- "${{BASH_SOURCE[0]}}")" && pwd)"

# Print the logo, or nothing when stdout is not a terminal that accepts color.
print_logo() {{
  if [ ! -t 1 ] || [ -n "${{NO_COLOR:-}}" ] || [ "${{TERM:-dumb}}" = dumb ]; then
    return 0
  fi
  [ -r "$_logolith_dir/logo.txt" ] || return 0

  # One color per line, from top to bottom.
  local line row=0 last
  local -a colors
  case "${{COLORTERM:-}}" in
    truecolor | 24bit)
      colors=(
{truecolor}
      )
      ;;
    *)
      colors=(
{palette_256}
      )
      ;;
  esac
  last=$((${{#colors[@]}} - 1))

  while IFS= read -r line || [ -n "$line" ]; do
    printf '\\033[1;%sm%s\\033[0m\\n' "${{colors[row]}}" "$line"
    if [ "$row" -lt "$last" ]; then row=$((row + 1)); fi
  done <"$_logolith_dir/logo.txt"
}}
"""

README_TEMPLATE = """# ASCII logo

Generated with [logolith]({project_url}). This directory contains:

- `logo.txt`: the versioned ASCII art.
- `logo.sh`: defines `print_logo`, which prints the art with the selected colors.

## Integration

Source the script from your CLI and call the function once, at startup. For a CLI
located next to the `logo/` directory:

```bash
script_dir="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"
source "$script_dir/logo/logo.sh"

print_logo
```

`logo.txt` and `logo.sh` must be installed in the same directory. The script needs
Bash 3.2 or later and has no other dependencies.

## Output

`print_logo` uses 24-bit color when `COLORTERM` is `truecolor` or `24bit`, and the
256-color palette otherwise. It prints nothing, and still succeeds, when:

- standard output is not a terminal;
- `NO_COLOR` is not empty;
- `TERM` is `dumb` or unset;
- `logo.txt` is missing.
"""


def line_colors(logo: str, colors: list[str]) -> list[Color]:
    """The color of each line, as the sample sheet shows it."""
    # The vertical mode only looks at the row, so one character per line is enough.
    probe = "\n".join("x" for _ in logo.splitlines())
    text = colorize.render(probe, colors, MODE)
    return [Color.parse(str(span.style).removeprefix("bold ")) for span in text.spans]


def _sgr(color: Color) -> str:
    return ";".join(color.get_ansi_codes())


def build_script(logo: str, *, colors: list[str]) -> str:
    """The complete text of `logo.sh`."""
    if not colors:
        raise ValueError(t("palette.empty"))
    if not logo.strip():
        raise ValueError(t("scaffold.blank"))
    resolved = line_colors(logo, colors)
    reduced = [color.downgrade(ColorSystem.EIGHT_BIT) for color in resolved]
    return SCRIPT_TEMPLATE.format(
        project_url=PROJECT_URL,
        truecolor="\n".join(f'        "{_sgr(color)}"' for color in resolved),
        palette_256="\n".join(f'        "{_sgr(color)}"' for color in reduced),
    )


def build_readme() -> str:
    """The integration guide that goes with the script."""
    return README_TEMPLATE.format(project_url=PROJECT_URL)
