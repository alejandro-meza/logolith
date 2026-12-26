# logolith catalog measurement

The delay occurred when entering text in the wizard and when running `fonts`. With
`demo-cli`, PyFiglet 1.0.4 loaded up to 2,991 glyphs per font to render a string
with eight distinct characters. In the profile, font loading accounted for about
93% of the time. Extracting more than one million rows from the start of lists
contributed particularly to that delay.

[The selective reader](../logolith/_catalog.py) checks the file against the
fingerprint bundled with the PyFiglet distribution. For printable ASCII text, the
first block of 95 characters is enough. All other text requires inspecting the
extended codes as well. Only the requested glyphs are decoded. PyFiglet renders
them in both cases.

Modified fonts, external files, missing fingerprints, and versions other than
1.0.4 use full loading. To support another version, verify the reading rules and
compare the catalog again with [the equivalence test](../tests/test_catalog.py).

## Reproduction

From the checkout root, with the development environment and PyFiglet 1.0.4
installed, you can measure Python and open the wizard.

```bash
.venv/bin/python benchmarks/fonts.py demo-cli
.venv/bin/logolith fonts demo-cli --preview --top 10
.venv/bin/logolith
```

The [Rust prototype](rust/src/lib.rs) replaces row selection for each font only
within the benchmark. To try it with Cargo and uv on Linux, you can build it in a
separate local directory.

```bash
uv pip install --python .venv/bin/python --target .local/glyphs ./benchmarks/rust
PYTHONPATH=.local/glyphs .venv/bin/python benchmarks/fonts.py demo-cli --rust
PYTHONPATH=.local/glyphs .venv/bin/python benchmarks/fonts.py Ñandú --rust --repeats 5
```

The script takes a baseline with the full reader, warms up each reader twice, and
alternates the measurement order. It requires all profiles to match in content
and order. The timings include discovering the fonts, reading them, rendering the
text, measuring, and sorting. The process is already running.

## Results from December 19, 2026

Linux, CPython 3.12.3, PyFiglet 1.0.4, 571 fonts. The `demo-cli` series have
twenty samples per reader and 568 profiles. The additional `Ñandú` test has five
samples and 564 profiles.

| Text and series | Full load, once | Python median / p95 | Rust median / p95 | Rust median savings |
|---|---:|---:|---:|---:|
| `demo-cli` 1 | 2143 ms | 212 / 236 ms | 199 / 217 ms | 13 ms |
| `demo-cli` 2 | 2393 ms | 217 / 240 ms | 206 / 237 ms | 11 ms |
| `Ñandú` | 2267 ms | 231 / 239 ms | 172 / 175 ms | 59 ms |

The agreed threshold for integrating Rust into the product was saving at least
100 ms and 25% over optimized Python in two series. The extension remains an
experiment. logolith installs and runs on Python.

In a separate comparison, running `python -m logolith fonts demo-cli --preview --top 10`
went from a median of **2483 ms to 354 ms**. The version before the selective
reader was compared with the optimized checkout, alternating five runs per version
after a warmup. Each run started a process with `COLUMNS=120` and `NO_COLOR=1`.
The 1715 output bytes matched across all samples. This timing includes process
startup and generating the page up to capturing stdout.
