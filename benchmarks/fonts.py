"""Compare the full font classification using the same renderer."""

from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from logolith import _catalog, art


def benchmark(text: str, repeats: int, rust: bool) -> None:
    readers = {"python": _catalog._glyphs}
    if rust:
        from _logolith_glyphs import glyphs

        readers["rust"] = glyphs

    with patch.object(_catalog, "measure_art", lambda *_: None):
        start = perf_counter()
        expected = art.classify(text)
        print(f"PyFiglet · {len(expected)} profiles · {(perf_counter() - start) * 1000:.1f} ms")

    # Detect an inactive reader before measuring it, even if the fallback
    # returns identical profiles.
    for name, reader in readers.items():
        with patch.object(_catalog, "_glyphs", reader):
            if _catalog.measure_art(text, "standard", art.NO_WRAP) is None:
                raise RuntimeError(f"Inactive reader: {name}. Check the PyFiglet 1.0.4 wheel.")

    times = {name: [] for name in readers}
    for step in range(repeats + 2):
        for name in reversed(readers) if step % 2 else readers:
            with patch.object(_catalog, "_glyphs", readers[name]):
                start = perf_counter()
                actual = art.classify(text)
                elapsed = (perf_counter() - start) * 1000
            if actual != expected:
                raise RuntimeError(f"Profile mismatch: {name}")
            if step >= 2:
                times[name].append(elapsed)

    for name, samples in times.items():
        p95 = statistics.quantiles(samples, n=20, method="inclusive")[18]
        print(f"{name} · median {statistics.median(samples):.1f} ms · p95 {p95:.1f} ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", nargs="?", default="demo-cli")
    parser.add_argument("--rust", action="store_true")
    parser.add_argument("--repeats", type=int, default=20)
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("--repeats requires at least 2 samples")
    benchmark(args.text, args.repeats, args.rust)
