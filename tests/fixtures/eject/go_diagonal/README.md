# ASCII logo

Generated with [logolith](https://github.com/alejandro-meza/logolith). This directory contains the colored art as a Go
package, with its colors already resolved:

- `logo.go`: defines `Lines`, `Width` and `Print()`. Its suggested path is
  `internal/logo/logo.go`, and its package is always `logo`.
- `logo.txt`, if it was exported: only a readable reference. The program does not read it: the colors belong
  to this exact art, so export the logo again to change it instead of editing `logo.txt`.

## Printing the logo

Call `Print()` once, at startup, from your CLI. It needs Go 1.21 or later and uses only the
standard library. For a module `example.com/myapp` with `logo.go` at
`internal/logo/logo.go`:

```go
package main

import "example.com/myapp/internal/logo"

func main() {
	logo.Print()
}
```

`Print` writes every span in bold, resets the style at the end of each line and uses 24-bit
color when `COLORTERM` is `truecolor` or `24bit`, or when `WT_SESSION` is not empty. In any
other case it uses the 256-color palette. It never interrupts the program, and it prints
nothing when:

- standard output is not a terminal;
- `NO_COLOR` is not empty;
- `TERM` is `dumb`;
- `TERM` is empty or unset and so are `WT_SESSION` and `TERM_PROGRAM`.

The classic Windows console shows no logo because it matches the last case.

## Drawing the data by hand

If your program already draws to the terminal, use `Lines` instead of `Print`. Each line
is a list of spans from left to right; keep the trailing spaces of `Text`. Each span has
`Text`, `RGB` (24-bit red, green and blue) and `ANSI256` (256-color palette index). For
256-color terminals, write `ESC[1;38;5;` followed by `ANSI256` and `m` instead of the
24-bit sequence. `Width` is the number of terminal columns that the art takes up.

If you place text next to the logo, note that many fonts end with a line that only has spaces.
Skip it when drawing if it gets in the way: it is kept because the colors were calculated with it.

```go
for _, line := range logo.Lines {
	for _, span := range line {
		fmt.Printf("\x1b[1;38;2;%d;%d;%dm%s", span.RGB[0], span.RGB[1], span.RGB[2], span.Text)
	}
	fmt.Print("\x1b[0m\n")
}
```

## Generating it again

The exact command is at the top of `logo.go`.
Run it from the project root after updating logolith, or with another font, mode or
colors to change the logo. It overwrites these files.
