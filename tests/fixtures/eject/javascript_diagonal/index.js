// Generated with logolith: https://github.com/alejandro-meza/logolith
// Version 0.4.0. To install it: pipx install logolith==0.4.0
// To generate this file again, run in Bash from the project root:
//   logolith eject demo --format javascript --font smblock --mode diagonal \
//       --colors '#ea580c,#b3497c,#7c3aed' \
//       -o tests/fixtures/eject/javascript_diagonal/index.js \
//       --readme-out tests/fixtures/eject/javascript_diagonal/README.md
import process from "node:process";

/** @typedef {{ readonly text: string, readonly rgb: readonly [number, number, number], readonly ansi256: number }} Span */

/** Terminal columns that the art takes up. */
export const width = 13;

/** @type {readonly (readonly Span[])[]} */
// prettier-ignore
export const lines = [
  [{"text": " ", "rgb": [234, 88, 12], "ansi256": 166}, {"text": " ", "rgb": [227, 86, 27], "ansi256": 166}, {"text": "▌", "rgb": [219, 84, 42], "ansi256": 166}, {"text": " ", "rgb": [212, 82, 57], "ansi256": 167}, {"text": " ", "rgb": [205, 80, 72], "ansi256": 167}, {"text": " ", "rgb": [197, 78, 87], "ansi256": 167}, {"text": " ", "rgb": [190, 76, 102], "ansi256": 131}, {"text": " ", "rgb": [183, 74, 117], "ansi256": 132}, {"text": " ", "rgb": [175, 72, 132], "ansi256": 132}, {"text": " ", "rgb": [168, 70, 147], "ansi256": 132}, {"text": " ", "rgb": [161, 68, 162], "ansi256": 133}, {"text": " ", "rgb": [153, 66, 177], "ansi256": 97}, {"text": " ", "rgb": [146, 64, 192], "ansi256": 97}],
  [{"text": "▞", "rgb": [227, 86, 27], "ansi256": 166}, {"text": "▀", "rgb": [219, 84, 42], "ansi256": 166}, {"text": "▌", "rgb": [212, 82, 57], "ansi256": 167}, {"text": "▞", "rgb": [205, 80, 72], "ansi256": 167}, {"text": "▀", "rgb": [197, 78, 87], "ansi256": 167}, {"text": "▖", "rgb": [190, 76, 102], "ansi256": 131}, {"text": "▛", "rgb": [183, 74, 117], "ansi256": 132}, {"text": "▚", "rgb": [175, 72, 132], "ansi256": 132}, {"text": "▀", "rgb": [168, 70, 147], "ansi256": 132}, {"text": "▖", "rgb": [161, 68, 162], "ansi256": 133}, {"text": "▞", "rgb": [153, 66, 177], "ansi256": 97}, {"text": "▀", "rgb": [146, 64, 192], "ansi256": 97}, {"text": "▖", "rgb": [139, 62, 207], "ansi256": 98}],
  [{"text": "▌", "rgb": [219, 84, 42], "ansi256": 166}, {"text": " ", "rgb": [212, 82, 57], "ansi256": 167}, {"text": "▌", "rgb": [205, 80, 72], "ansi256": 167}, {"text": "▛", "rgb": [197, 78, 87], "ansi256": 167}, {"text": "▀", "rgb": [190, 76, 102], "ansi256": 131}, {"text": " ", "rgb": [183, 74, 117], "ansi256": 132}, {"text": "▌", "rgb": [175, 72, 132], "ansi256": 132}, {"text": "▐", "rgb": [168, 70, 147], "ansi256": 132}, {"text": " ", "rgb": [161, 68, 162], "ansi256": 133}, {"text": "▌", "rgb": [153, 66, 177], "ansi256": 97}, {"text": "▌", "rgb": [146, 64, 192], "ansi256": 97}, {"text": " ", "rgb": [139, 62, 207], "ansi256": 98}, {"text": "▌", "rgb": [131, 60, 222], "ansi256": 98}],
  [{"text": "▝", "rgb": [212, 82, 57], "ansi256": 167}, {"text": "▀", "rgb": [205, 80, 72], "ansi256": 167}, {"text": "▘", "rgb": [197, 78, 87], "ansi256": 167}, {"text": "▝", "rgb": [190, 76, 102], "ansi256": 131}, {"text": "▀", "rgb": [183, 74, 117], "ansi256": 132}, {"text": "▘", "rgb": [175, 72, 132], "ansi256": 132}, {"text": "▘", "rgb": [168, 70, 147], "ansi256": 132}, {"text": "▝", "rgb": [161, 68, 162], "ansi256": 133}, {"text": " ", "rgb": [153, 66, 177], "ansi256": 97}, {"text": "▘", "rgb": [146, 64, 192], "ansi256": 97}, {"text": "▝", "rgb": [139, 62, 207], "ansi256": 98}, {"text": "▀", "rgb": [131, 60, 222], "ansi256": 98}, {"text": " ", "rgb": [124, 58, 237], "ansi256": 99}],
];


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
      logo += `\x1b[1;38;${color}m${text}`;
    }
    logo += "\x1b[0m\n";
  }
  // A closed terminal is not a reason to stop the program.
  const ignore = () => {};
  process.stdout.once("error", ignore);
  process.stdout.write(logo, (error) => {
    if (!error) process.stdout.off("error", ignore);
  });
}
