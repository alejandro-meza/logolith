# ASCII logo

Generated with [logolith](https://github.com/alejandro-meza/logolith). This directory contains the colored art as a C#
class, with its colors already resolved:

- `Logo.cs`: defines `Logo` with `Print()`, `Lines` and `Width`. Its suggested path is
  `Logo/Logo.cs`. It uses only the standard library and never reads `logo.txt`.
- `logo.txt`, if it was exported: only a readable reference. The program does not read it.

## Printing the logo

`Logo` is an `internal static class` in the global namespace: any file in the same project
can call it without a `using` directive, and it does not become part of your public API.
If your project
already has a type or a namespace called `Logo`, wrap the class in a namespace of your own.
It needs .NET 8 or later (C# 9 or later). .NET 10 is recommended: .NET 8 reached the end
of its support in November 2026 and is kept here only as the minimum.

Copy `Logo.cs` into a console project, for example at `Logo/Logo.cs` (SDK-style projects
include `.cs` files in subfolders by default), and put this complete program in
`Program.cs`, replacing its contents, then run `dotnet run`:

```csharp
internal static class Program
{
    private static void Main()
    {
        Logo.Print();
    }
}
```

`Logo.Print()` writes every span in bold, resets the style at the end of each line and uses
24-bit color when `COLORTERM` is `truecolor` or `24bit`, or when `WT_SESSION` is not empty.
In any other case it uses the 256-color palette. A closed terminal does not
interrupt the program, and on Windows it sets the
console output encoding to UTF-8 while printing and restores the previous encoding
afterwards. It prints nothing when:

- standard output is not a terminal (for example, a pipe or a redirected file);
- `NO_COLOR` is not empty;
- `TERM` is `dumb`;
- `TERM` is empty or unset, and so are `WT_SESSION` and `TERM_PROGRAM`.

The classic Windows console sets none of `TERM`, `WT_SESSION` or `TERM_PROGRAM`, so it
shows no logo rather than raw escape codes. Windows Terminal sets `WT_SESSION` in most
sessions, and terminals such as VS Code's set `TERM_PROGRAM` when `TERM` is missing.

## Drawing the data by hand

If your program already draws to the terminal, use `Logo.Lines` instead of `Logo.Print()`.
Each line is a list of spans from left to right; keep the trailing spaces of `Text`. Each
span has `Text` (`string`), `R`, `G` and `B` (`byte`, the 24-bit color components) and
`Ansi256` (`byte`, the 256-color palette index). For 256-color terminals, write
`ESC[1;38;5;` followed by `Ansi256` and `m` instead of the 24-bit sequence.
`Logo.Width` is an `int` constant with the number of terminal columns that the art takes
up, counting two for double-width characters, so you can place text beside the logo or
decide whether it fits.

If you place text next to the logo, note that many fonts end with a line that only has spaces.
Skip it when drawing if it gets in the way: it is kept because the colors were calculated with it.

```csharp
using System;

internal static class Program
{
    private static void Main()
    {
        foreach (var line in Logo.Lines)
        {
            foreach (var span in line)
            {
                Console.Out.Write($"\u001b[1;38;2;{span.R};{span.G};{span.B}m{span.Text}");
            }
            Console.Out.Write("\u001b[0m\n");
        }
    }
}
```

## Reference file and updates

`logo.txt`, if it was exported, is only a readable reference: `Logo.cs` never reads it. The
colors belong to this exact art, mode and colors, so editing `logo.txt` changes nothing in
the program. To change the logo, its font, colors or mode, run `logolith eject` again
instead of editing `logo.txt` or `Logo.cs` by hand.

## Generating it again

The exact command is at the top of `Logo.cs`.
Run it from the project root after updating logolith, or with another font, mode or
colors to change the logo. It overwrites these files.
