"""Record in every export the version and the commands that install it and generate it again.

Without them, changing a logo starts by guessing its font and its colors from the art.
"""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path

from . import __version__

#: Wider than this, the command continues on the next line.
_WIDTH = 88


def project_root(path: Path) -> Path:
    """The repository that contains `path`, or the current directory if there is none."""
    resolved = path.resolve()
    return next((parent for parent in resolved.parents if (parent / ".git").exists()), Path.cwd())


def project_path(path: Path, root: Path) -> str:
    """`path` from the root of the project.

    The exported file may be published, so a path outside the project keeps only its name.
    """
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.name


def _quote(value: str, *, ascii_only: bool = False) -> str:
    plain = value.isprintable() and (value.isascii() or not ascii_only)
    if plain and "*/" not in value and "/*" not in value:
        return shlex.quote(value)
    # A line break, or the end of a block comment, would let the text out of the comment.
    escaped = "".join(
        f"\\{char}"
        if char in "\\'"
        else char
        if char.isprintable() and (char.isascii() or not ascii_only)
        # Its bytes and not \u: the Bash 3.2 of macOS does not know that escape.
        else "".join(f"\\x{byte:02x}" for byte in char.encode())
        for char in value
    )
    escaped = escaped.replace("*/", "*\\x2f").replace("/*", "\\x2f*")
    return f"$'{escaped}'"


def eject_command(
    wordmark: str,
    *,
    output_format: str = "python",
    package: str | None = None,
    font: str,
    mode: str,
    seed: int = 0,
    colors: list[str],
    resource_rel: str | None = None,
    runtime: bool = False,
    output: Path | None = None,
    resource_out: Path | None = None,
    readme_out: Path | None = None,
) -> list[str]:
    """The `eject` command with every choice explicit, one piece per option.

    A logo picked from a manifest does not depend on that manifest to be generated again.
    """
    options: list[tuple[str, str | None]] = []
    if output_format != "python":
        options.append(("--format", output_format))
    if package:
        options.append(("--package", package))
    options += [("--font", font), ("--mode", mode)]
    if mode == "noise":
        options.append(("--seed", str(seed)))
    options.append(("--colors", ",".join(colors)))
    if resource_rel and resource_rel != "logo/logo.txt":
        options.append(("--resource-rel", resource_rel))
    if runtime:
        options.append(("--runtime", None))
    paths = [("-o", output), ("--resource-out", resource_out), ("--readme-out", readme_out)]
    given = [(name, path) for name, path in paths if path]
    if given:
        root = project_root(given[0][1])
        options += [(name, project_path(path, root)) for name, path in given]

    def quote(value: str) -> str:
        # Microsoft's compiler reads a header in the local code page.
        return _quote(value, ascii_only=output_format == "c")

    pieces = [name if value is None else f"{name} {quote(value)}" for name, value in options]
    if wordmark.startswith("-"):
        return ["logolith eject", *pieces, f"-- {quote(wordmark)}"]
    return [f"logolith eject {quote(wordmark)}", *pieces]


def _wrap(pieces: list[str]) -> list[str]:
    lines = [pieces[0]]
    for piece in pieces[1:]:
        if len(lines[-1]) + len(piece) + 1 > _WIDTH:
            lines[-1] += " \\"
            lines.append(f"    {piece}")
        else:
            lines[-1] += f" {piece}"
    return lines


def install_command(version: str) -> str:
    """How to get that version. A development one is not on PyPI, so it is not pinned."""
    published = re.fullmatch(r"[0-9]+(\.[0-9]+)*", version) and version != "0.0.0"
    return f"pipx install logolith=={version}" if published else "pipx install logolith"


def stamp(source: str, command: list[str], *, comment: str | None) -> str:
    """Add the version and both commands below the first line of an exported file.

    `comment` starts a comment in its language: "/*" writes a block, because in C a line
    comment that ends in a backslash continues on the next line. JSON has no comments, so it
    gets three fields.
    """
    version = __version__.partition("+")[0]
    if comment is None:
        fields = {
            "logolith": version,
            "install": install_command(version),
            "command": " ".join(command),
        }
        added = "".join(
            f"  {json.dumps(name)}: {json.dumps(value, ensure_ascii=False)},\n"
            for name, value in fields.items()
        )
        return source.replace("{\n", "{\n" + added, 1)
    header = [
        f"Version {version}. To install it: {install_command(version)}",
        "To generate this file again, run in Bash from the project root:",
    ]
    header += [f"  {line}" for line in _wrap(command)]
    first, _, rest = source.partition("\n")
    if comment == "/*":
        block = [f"/* {header[0]}", *(f" * {line}" for line in header[1:]), " */"]
        return "\n".join([first, *block, rest])
    return "\n".join([first, *(f"{comment} {line}" for line in header), rest])


def stamp_guide(guide: str, output: Path | None, *, comment: str | None) -> str:
    """Tell the reader of a guide where the command is."""
    file = f"`{output.name}`" if output else "the generated file"
    place = f"in the `command` field of {file}" if comment is None else f"at the top of {file}"
    return (
        f"{guide.rstrip()}\n\n## Generating it again\n\n"
        f"The exact command is {place}.\n"
        "Run it from the project root after updating logolith, or with another font, mode or\n"
        "colors to change the logo. It overwrites these files.\n"
    )
