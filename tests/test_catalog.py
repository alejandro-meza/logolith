"""Compatibility of selective measurement with the PyFiglet reader."""

import pyfiglet
import pytest

from logolith import _catalog, art

supported = pytest.mark.skipif(
    getattr(pyfiglet, "__version__", None) != "1.0.4", reason="Other versions use PyFiglet"
)


@supported
def test_complete_bundled_glyphs_and_layout_match_pyfiglet():
    for filename in sorted(_catalog._bundled()):
        font = filename[:-4]
        original = pyfiglet.FigletFont(font)
        text = "".join(map(chr, original.chars))
        subset = _catalog._SubsetFont(font, text)
        ascii_font = _catalog._SubsetFont(font, "".join(map(chr, range(32, 127))))
        assert ascii_font.chars == {k: v for k, v in original.chars.items() if 32 <= k < 127}, font
        for field in ("height", "hardBlank", "smushMode", "printDirection", "chars", "width"):
            assert getattr(subset, field) == getattr(original, field), (font, field)


@supported
@pytest.mark.parametrize(
    "font,text",
    [
        ("slant", "demo-cli"),
        ("bigmono12", "Ñandú Äß λ"),
        ("smblock", "a  b\nc"),
        ("ivrit", "RTL"),
        ("mnemonic", "A\x1bZ!"),
        ("term", " "),
        ("standard", ""),
    ],
)
def test_catalog_render_matches_full_render_including_padding(font, text):
    assert _catalog.measure_art(text, font, art.NO_WRAP) is not None
    assert art.render(text, font, for_catalog=True) == art.render(text, font)


@supported
def test_only_requested_glyphs_are_decoded():
    subset = _catalog._SubsetFont("bigmono12", "demo-cli")
    assert subset.chars.keys() == subset.width.keys() == set(map(ord, "demo-cli"))


def test_other_versions_use_the_original_loader(monkeypatch):
    monkeypatch.setattr(pyfiglet, "__version__", "2.0.0", raising=False)
    assert _catalog.measure_art("abc", "standard", art.NO_WRAP) is None
    assert art.render("abc", "standard", for_catalog=True) == art.render("abc", "standard")


@supported
def test_local_fonts_use_the_original_loader(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = pyfiglet.FigletFont.preloadFont("standard")
    (tmp_path / "local-only.flf").write_text(data, encoding="utf-8")
    assert _catalog.measure_art("abc", "local-only", art.NO_WRAP) is None
    assert art.render("abc", "local-only", for_catalog=True) == art.render("abc", "standard")


@supported
def test_subset_failure_does_not_hide_a_working_font(monkeypatch):
    def fail(*args):
        raise ValueError("Unexpected header")

    monkeypatch.setattr(_catalog, "_glyphs", fail)
    assert art.render("demo-cli", "slant", for_catalog=True) == art.render("demo-cli", "slant")


@supported
def test_modified_bundled_font_uses_the_original_loader(tmp_path, monkeypatch):
    path = tmp_path / "standard.flf"
    original = _catalog._FONT_DIR / path.name
    path.write_bytes(original.read_bytes())
    monkeypatch.setattr(_catalog, "_FONT_DIR", tmp_path)
    assert _catalog.measure_art("abc", "standard", art.NO_WRAP) is not None
    path.write_bytes(path.read_bytes() + b"\n")
    assert _catalog.measure_art("abc", "standard", art.NO_WRAP) is None
