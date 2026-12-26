"""Catalogue browsing: one order and one pagination for the wizard and the CLI."""

from __future__ import annotations

import math
from types import SimpleNamespace

import pytest
import questionary
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.output import DummyOutput
from typer.testing import CliRunner

from logolith import art, sheet, wizard
from logolith.cli import app


@pytest.fixture(scope="module")
def knocker():
    return art.classify("knocker")


def test_browse_keeps_only_usable_fonts(knocker):
    names = [p.name for p in art.browse(knocker)]
    assert all(p.usable for p in art.browse(knocker))
    assert "runic" not in names
    assert "term" not in names


def test_browse_puts_recommended_first_then_orders_by_width(knocker):
    browsed = art.browse(knocker)
    assert [p.name for p in browsed[:3]] == ["slant", "smblock", "standard"]
    rest = [(p.width, p.height, p.name) for p in browsed[3:]]
    assert rest == sorted(rest)
    assert not set(art.RECOMMENDED_FONTS) & {p.name for p in browsed[3:]}


def test_browse_filters_by_tier_without_recommended_outside_it(knocker):
    browsed = art.browse(knocker, tier="medium")
    assert browsed
    assert all(p.tier == "medium" for p in browsed)
    assert not set(art.RECOMMENDED_FONTS) & {p.name for p in browsed}
    assert browsed[0].width == min(p.width for p in browsed)


def test_browse_filters_ascii(knocker):
    browsed = art.browse(knocker, ascii_only=True)
    assert browsed
    assert all(p.ascii_only for p in browsed)
    assert "smblock" not in {p.name for p in browsed}


def test_page_counts_from_the_measured_total(knocker):
    browsed = art.browse(knocker, tier="compact")
    total = len(browsed)
    pages = math.ceil(total / 10)

    last = art.page(browsed, pages, 10)
    assert (last.pages, last.total) == (pages, total)
    assert last.start == (pages - 1) * 10 + 1
    assert len(last.items) == total - last.start + 1
    assert last.items[-1] is browsed[-1]

    first = art.page(browsed, 1, 10)
    assert first.start == 1
    assert first.items == browsed[:10]


@pytest.mark.parametrize("number", [0, 3])
def test_page_out_of_range_raises(number):
    with pytest.raises(ValueError, match="there are 2"):
        art.page(list(range(15)), number, 10)


def test_page_size_zero_is_a_single_page():
    one = art.page(list(range(37)), 1, 0)
    assert (one.pages, one.total, len(one.items)) == (1, 37, 37)


# --- fonts --preview ------------------------------------------------------------

runner = CliRunner()


def test_fonts_preview_draws_the_requested_page(knocker):
    result = runner.invoke(app, ["fonts", "knocker", "--preview", "--top", "20", "--page", "2"])
    assert result.exit_code == 0, result.output

    browsed = art.browse(knocker)
    pages = math.ceil(len(browsed) / 20)
    assert f"page 2 of {pages}" in result.output
    lines = result.output.splitlines()
    header_at = []
    for position, profile in enumerate(browsed[20:40], start=21):
        header = f"{position} {profile.name} · {profile.width}×{profile.height}"
        found = [(row, line.find(header)) for row, line in enumerate(lines) if header in line]
        assert found, header
        row, column = found[0]
        header_at.append((row, column))
        art_lines = art.render("knocker", profile.name).splitlines()
        for offset, art_line in enumerate(art_lines, start=1):
            if art_line.strip():
                drawn = lines[row + offset][column : column + len(art_line)]
                assert drawn.rstrip() == art_line.rstrip(), profile.name
    assert header_at == sorted(header_at), "positions must read left to right, top to bottom"
    assert not any(line.startswith("20 ") for line in lines)


def _cell(width, height=1):
    return (width, [None] * height)


def test_grid_packs_rows_first_within_the_width():
    cells = [_cell(20), _cell(20), _cell(20), _cell(30), _cell(80), _cell(10)]
    rows = sheet._grid_rows(cells, 80)
    assert [len(row) for row in rows] == [3, 1, 1, 1]
    assert [cell for row in rows for cell in row] == cells
    for row in rows:
        used = sum(w for w, _ in row) + sheet.FONT_GRID_GAP * (len(row) - 1)
        assert used <= 80 or len(row) == 1


def test_grid_keeps_a_cell_wider_than_the_terminal_on_its_own_row():
    rows = sheet._grid_rows([_cell(10), _cell(120), _cell(10)], 80)
    assert [len(row) for row in rows] == [1, 1, 1]


def test_preview_puts_several_fonts_per_row_on_a_wide_terminal(knocker):
    from io import StringIO

    from rich.console import Console

    out = StringIO()
    page = art.page(art.browse(knocker), 1, 10)
    sheet.print_font_page(Console(file=out, width=160), "knocker", page)
    rows_with_headers = [line for line in out.getvalue().splitlines() if line.count("×") >= 2]
    assert rows_with_headers, "expected at least one row holding two or more fonts"


def test_fonts_preview_page_out_of_range_says_how_many_pages():
    result = runner.invoke(app, ["fonts", "knocker", "--preview", "--page", "999"])
    assert result.exit_code == 1
    assert "there are " in result.output
    assert "999" in result.output


def test_fonts_preview_requires_a_wordmark():
    result = runner.invoke(app, ["fonts", "--preview"])
    assert result.exit_code == 1
    assert "logo text" in result.output


# --- wizard ---------------------------------------------------------------------


class FakeQuestionary:
    """Stands in for questionary: each select() answers with the next scripted pick.

    A pick is a function of the offered choices, so a test can say "the choice
    labelled X" without knowing its value. Every menu is recorded for assertions.
    """

    import questionary as _real

    Choice = _real.Choice
    Separator = _real.Separator
    Style = _real.Style

    def __init__(self, picks, text=None):
        self.picks = list(picks)
        self.menus = []
        self.hints = []
        self.text_answer = text

    def select(self, message, choices, instruction=None, **_):
        self.menus.append((message, choices))
        self.hints.append(instruction)
        pick = self.picks.pop(0)
        return _Answer(pick(choices))

    def text(self, *_, **__):
        return _Answer(self.text_answer)


class _Answer:
    def __init__(self, value):
        self.value = value
        self.application = SimpleNamespace(key_bindings=KeyBindings())

    def ask(self):
        return self.value


def labelled(text):
    def pick(choices):
        matches = [c for c in choices if isinstance(c, FakeQuestionary.Choice) and text in c.title]
        assert matches, f"no choice labelled {text!r}"
        return matches[0].value

    return pick


def font_at(position):
    return labelled(f"{position:>3} ")


def cancel(_choices):
    return None


def titles(choices):
    return [c.title for c in choices if isinstance(c, FakeQuestionary.Choice)]


@pytest.fixture
def counted_classify(monkeypatch, knocker):
    calls = []

    def fake(text, fonts=None):
        calls.append(text)
        return knocker

    monkeypatch.setattr(art, "classify", fake)
    return calls


@pytest.fixture
def wizard_width(monkeypatch):
    """Pin the wizard console to a known width; returns a setter for resizes."""

    def set_width(width):
        monkeypatch.setattr(wizard.console, "_width", width)

    set_width(120)
    return set_width


def test_wizard_chooses_from_the_third_page_measuring_once(counted_classify, knocker, wizard_width):
    starts = sheet.grid_page_starts(art.browse(knocker), 120)
    position = starts[2] + 2  # second font of the third page
    fake = FakeQuestionary([labelled("Next page"), labelled("Next page"), font_at(position)])
    chosen = wizard._choose_font(fake, "knocker")
    assert chosen == art.browse(knocker)[position - 1].name
    assert counted_classify == ["knocker"]


def test_wizard_hides_navigation_past_the_ends(counted_classify, knocker, wizard_width):
    starts = sheet.grid_page_starts(art.browse(knocker), 120)
    picks = [labelled("Next page")] * (len(starts) - 1) + [font_at(starts[-1] + 1)]
    fake = FakeQuestionary(picks)
    wizard._choose_font(fake, "knocker")

    first, last = titles(fake.menus[0][1]), titles(fake.menus[-1][1])
    assert not any("Previous page" in t for t in first)
    assert any("Next page" in t for t in first)
    assert not any("Next page" in t for t in last)
    assert any("Previous page" in t for t in last)


def test_wizard_page_size_follows_the_terminal_width(counted_classify, wizard_width):
    sizes = {}
    for width in (80, 200):
        wizard_width(width)
        fake = FakeQuestionary([cancel])
        wizard._choose_font(fake, "knocker")
        sizes[width] = sum(1 for t in titles(fake.menus[0][1]) if "×" in t)
    assert sizes[80] < sizes[200]


def test_wizard_resize_between_pages_neither_skips_nor_repeats(
    counted_classify, knocker, wizard_width
):
    fake = FakeQuestionary([labelled("Next page"), cancel])
    shown = []
    original = sheet.print_font_page

    def record(console, wordmark, current):
        shown.append(current)
        wizard_width(200)  # the person widens the terminal after the first page
        original(console, wordmark, current)

    wizard_width(80)
    import logolith.wizard as module

    module.sheet.print_font_page = record
    try:
        wizard._choose_font(fake, "knocker")
    finally:
        module.sheet.print_font_page = original
    first, second = shown
    assert second.start == first.start + len(first.items)
    assert second.number == first.number + 1


def test_grid_pages_hold_two_rows_and_cover_every_font(knocker):
    browsed = art.browse(knocker)
    for width in (60, 80, 120, 200):
        starts = sheet.grid_page_starts(browsed, width)
        assert starts[0] == 0 and starts == sorted(set(starts))
        for number in range(1, len(starts) + 1):
            page = sheet.grid_page(browsed, width, number=number)
            cells = [
                (sheet._cell_width(pos, prof), None)
                for pos, prof in enumerate(page.items, start=page.start)
            ]
            assert len(sheet._grid_rows(cells, width)) <= sheet.FONT_GRID_ROWS
        last = sheet.grid_page(browsed, width, number=len(starts))
        assert last.start - 1 + len(last.items) == len(browsed)


def test_grid_page_by_anchor_starts_there_and_out_of_range(knocker):
    browsed = art.browse(knocker)
    starts = sheet.grid_page_starts(browsed, 120)
    aligned = sheet.grid_page(browsed, 120, anchor=starts[3])
    assert (aligned.number, aligned.start) == (4, starts[3] + 1)
    assert aligned.items == sheet.grid_page(browsed, 120, number=4).items
    shifted = sheet.grid_page(browsed, 120, anchor=starts[3] + 1)
    assert (shifted.number, shifted.start) == (5, starts[3] + 2)  # counts as the next page
    with pytest.raises(ValueError, match=f"there are {len(starts)}"):
        sheet.grid_page(browsed, 120, number=len(starts) + 1)


def test_previous_grid_start_is_the_start_of_the_page_before(knocker):
    browsed = art.browse(knocker)
    starts = sheet.grid_page_starts(browsed, 120)
    assert sheet.previous_grid_start(browsed, 120, starts[2]) == starts[1]
    assert sheet.previous_grid_start(browsed, 120, starts[1]) == 0
    assert sheet.previous_grid_start(browsed, 120, 0) == 0


def test_wizard_next_then_previous_returns_to_the_same_page(counted_classify, wizard_width):
    fake = FakeQuestionary(
        [
            labelled("Next page"),
            labelled("Next page"),
            labelled("Previous page"),
            cancel,
        ]
    )
    wizard._choose_font(fake, "knocker")
    second, back = titles(fake.menus[1][1]), titles(fake.menus[3][1])
    assert [t for t in second if "×" in t] == [t for t in back if "×" in t]


def test_wizard_cancel_returns_none(counted_classify):
    assert wizard._choose_font(FakeQuestionary([cancel]), "knocker") is None


def test_wizard_run_writes_nothing_when_the_font_menu_is_cancelled(
    counted_classify, monkeypatch, tmp_path
):
    import questionary

    fake = FakeQuestionary([cancel], text="knocker")
    monkeypatch.setattr(questionary, "select", fake.select)
    monkeypatch.setattr(questionary, "text", fake.text)
    monkeypatch.chdir(tmp_path)
    wizard.run()
    assert list(tmp_path.iterdir()) == []
    assert fake.menus[0][0] == "Choose the font"


def test_wizard_empty_filter_returns_to_the_filter_menu(monkeypatch, knocker):
    only_unicode = [p for p in knocker if not p.ascii_only]
    monkeypatch.setattr(art, "classify", lambda text, fonts=None: only_unicode)
    fake = FakeQuestionary(
        [
            labelled("ASCII only: no"),  # leaves nothing to show
            labelled("ASCII only: yes"),  # filter menu: turn it back off
            labelled("All tiers"),
            font_at(1),
        ]
    )
    chosen = wizard._choose_font(fake, "knocker")
    assert [message for message, _ in fake.menus] == [
        "Choose the font",
        "Filter the catalog",
        "Filter the catalog",
        "Choose the font",
    ]
    assert chosen == art.browse(only_unicode)[0].name


@pytest.mark.parametrize(
    "change",
    [
        [labelled("Filter by tier"), labelled("medium (")],
        [labelled("ASCII only: no")],
    ],
)
def test_wizard_changing_a_filter_goes_back_to_page_one(counted_classify, change):
    fake = FakeQuestionary([labelled("Next page"), *change, cancel])
    wizard._choose_font(fake, "knocker")
    assert any("Previous page" in t for t in titles(fake.menus[1][1]))
    assert not any("Previous page" in t for t in titles(fake.menus[-1][1]))


LEFT, RIGHT, DOWN, ENTER = "\x1b[D", "\x1b[C", "\x1b[B", "\r"


def browse_with_keys(monkeypatch, profiles, keys):
    """Drive the real questionary menu; returns the font and the pages drawn."""
    pages = []
    draw = sheet.print_font_page

    def record(console, wordmark, page):
        pages.append(page.start)
        draw(console, wordmark, page)

    monkeypatch.setattr(sheet, "print_font_page", record)
    with create_pipe_input() as pipe, create_app_session(input=pipe, output=DummyOutput()):
        pipe.send_text(keys)
        return wizard._choose_font(questionary, "knocker", profiles), pages


def test_arrows_turn_pages_from_any_choice(monkeypatch, knocker):
    font, pages = browse_with_keys(monkeypatch, knocker, RIGHT + DOWN + RIGHT + LEFT + ENTER)
    assert len(pages) == 4
    assert pages[0] == 1 < pages[1] < pages[2]
    assert pages[3] == pages[1]
    assert font == art.browse(knocker)[pages[1] - 1].name


def test_arrows_do_nothing_at_the_ends(monkeypatch, knocker):
    font, pages = browse_with_keys(monkeypatch, knocker, LEFT + ENTER)
    assert (font, pages) == ("slant", [1])
    only_page = art.browse(knocker)[:2]
    font, pages = browse_with_keys(monkeypatch, only_page, RIGHT + ENTER)
    assert (font, pages) == ("slant", [1])


def test_arrow_hint_only_shows_with_several_pages(knocker):
    fake = FakeQuestionary([lambda _: None])
    wizard._choose_font(fake, "knocker", knocker)
    assert "← →" in fake.hints[0]
    fake = FakeQuestionary([lambda _: None])
    wizard._choose_font(fake, "knocker", art.browse(knocker)[:2])
    assert fake.hints == [" "]
