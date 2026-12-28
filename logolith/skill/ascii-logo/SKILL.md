---
name: ascii-logo
description: >
  Creates ASCII art logos and banners for terminal CLIs with the `logolith` tool: generates the
  wordmark, lets the user pick font and colors from numbered variants, and integrates the result
  into the CLI's startup as versioned files. Use when the user wants an ASCII logo, banner,
  wordmark, splash or header for a command-line tool; asks for "figlet text", a startup banner or
  branding for a CLI in Python, Bash, Rust, JavaScript, TypeScript, Go, C, C++, C#, PowerShell or
  another language; or wants an app name turned into ASCII art. Also
  use to choose or preview figlet fonts and to change the colors of an existing logo.
---

# ascii-logo

Takes the name of a CLI to an ASCII logo shown at startup. `logolith` does the work; this skill
says in which order to use it, what the user decides and how to connect the result.

It is not for drawings, mascots, diagrams or converting images to ASCII.

## Rules

1. **`logolith` generates the art, never you.** Do not write it or touch it up by hand: it comes
   out misaligned and cannot be regenerated.
2. **The user picks the colors in their own terminal.** You cannot see ANSI colors: choosing for
   them is choosing blind.
3. **Text, font and palette belong to the target project.** Derive them from it or ask. Do not use
   the colors in these examples or those of another project.
4. **Every character or line carries its own style.** Wrapping the whole block in one style
   (`console.print(f"[cyan]{logo}[/cyan]")`) makes it a single color. The code `logolith` generates
   already does this right: do not rewrite it.

## 0. Check the tool

```bash
logolith --version
```

If it is missing, stop and offer to install it. Do not replace it with `pyfiglet` or with art of
your own.

```bash
pipx install logolith
```

`logolith <command> --help` has the exact options. If it differs from this document, the help is
right. Messages come out in English or Spanish, depending on the user's settings; commands, options
and file formats do not change.

## 1. Text and font

Use the CLI's name, short. Measure it before proposing a font:

```bash
logolith fonts "my-cli"                      # width in the tested fonts, and a recommendation
logolith fonts "my-cli" --preview --ascii    # the catalog drawn in pages (--page N)
```

It has to fit in 80 columns, preferably in 60. `slant` suits short names; `smblock` is the most
compact and works for long ones, but uses characters outside ASCII. You can judge the font
yourself, because it does not depend on color.

## 2. Palette

```bash
logolith palette /path/to/project
```

If it detects no colors, or the ones it detects do not represent the project, ask the user.

## 3. The user picks the variant

Build the command and ask the user to run it **in their terminal**. Use absolute paths, because
their working directory is not yours, and quote the colors, because `#` starts a comment in the
shell:

```bash
logolith sheet "my-cli" --project /path/to/project --font slant --mode all \
  --manifest /tmp/my-cli-variants.json
```

They answer with a number. The manifest records the font, colors and mode of each one.

- Color sources, repeatable and combinable: `--project`, `--color "#2563eb"`,
  `--blend "#cc0000:#00aaaa"` (blends two colors) and `--palettes-file`.
- Modes: `zones`, `horizontal`, `vertical`, `diagonal` and `noise`. `logolith modes` describes them.
- For a Bash CLI, show only `--mode vertical`: it is the only one Bash supports.
- Keep the sheet under about 24 variants: fix the font with `--font` and limit the colors with
  `--top` before opening up the modes.
- If it warns that the output is not a real terminal, you ran it yourself: that is not enough to
  choose.

If the user would rather do it all alone, `logolith` with no arguments opens a wizard. Do not open
it yourself: it waits for keyboard input.

## 4. Generate the files

From the project root, with the chosen number. For a Python CLI:

```bash
logolith eject --package my_cli --manifest /tmp/my-cli-variants.json --pick 7 \
  -o my_cli/logo/__init__.py --resource-out my_cli/logo/logo.txt \
  --readme-out my_cli/logo/README.md
```

For a Bash CLI:

```bash
logolith eject --format bash --manifest /tmp/my-cli-variants.json --pick 7 \
  -o logo/logo.sh --resource-out logo/logo.txt --readme-out logo/README.md
```

For Rust, JavaScript, TypeScript, Go, C/C++, C# or PowerShell, use that `--format` (`c` covers
both C and C++) and write a single file, such as `src/logo/mod.rs`, `src/logo/index.js`,
`src/logo/index.ts`, `internal/logo/logo.go`, `src/logo.h`, `Logo/Logo.cs` or `logo/logo.ps1`:

```bash
logolith eject --format rust --manifest /tmp/my-cli-variants.json --pick 7 \
  -o src/logo/mod.rs --readme-out src/logo/README.md
```

For any other language, `--format json` gives the art with its colors as data.

- **It overwrites those files without warning.** If they exist, check first for changes made by
  hand.
- With a `src/` layout, the paths include `src/` and `--package` does not.
- Use `--runtime` only if the user wants to change font or mode when running their CLI.

## 5. Connect it and check

In Python, `render_logo()` does not look at where it prints: in a narrow terminal the art breaks,
and with redirected output it pollutes the data. Call it once, when the menu or the initial screen
opens, with the guard in `references/cli-integration.md`. That file also covers shipping `logo.txt`
in the installed package, and the other languages.

Before calling it done:

- the CLI shows the logo once, and the user confirms the colors in their terminal;
- in a 40-column terminal it does not appear broken;
- `my-cli | cat` and the subcommands with output for scripts do not include it;
- in Python and Bash, `logo/logo.txt` is in the installed package; the other formats do not read it.
