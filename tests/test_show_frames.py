"""Runs the real shows, to catch the ones that crash or never light anything."""

import logging
from itertools import islice, pairwise

import pytest

from pyramidtriangles.grid import Face, Pyramid
from pyramidtriangles.shows import load_shows, random_shows
from pyramidtriangles.shows.cycle_hsv import CycleHSV
from pyramidtriangles.shows.fuck_your_burn import LETTERS_TIME, FuckYourBurn
from pyramidtriangles.shows.gears import Gears
from pyramidtriangles.shows.strobe import Strobe
from pyramidtriangles.shows.top_down import TopDown
from pyramidtriangles.shows.warp import Warp

from .conftest import build_pyramid

FRAMES = 60
# Tests define shows too, so only use the ones from the package.
SHOWS = [
    pytest.param(cls, id=name) for name, cls in load_shows() if cls.__module__.startswith('pyramidtriangles.shows.')
]


def play(show, frames):
    delays = list(islice(show.next_frame(), frames))
    assert delays
    assert all(delay > 0 for delay in delays)


@pytest.mark.parametrize('show_cls', SHOWS)
def test_show_on_single_panel(show_cls, pyramid, caplog):
    model = pyramid.face.model
    show = show_cls(pyramid)

    was_lit = False
    for delay in islice(show.next_frame(), FRAMES):
        assert delay > 0
        was_lit = was_lit or bool(model.lit_by_universe())

    assert was_lit
    assert [r for r in caplog.records if r.levelno >= logging.ERROR] == []


@pytest.mark.parametrize('show_cls', SHOWS)
def test_show_on_full_pyramid(show_cls, full_pyramid):
    play(show_cls(full_pyramid), 10)


@pytest.mark.parametrize('show_cls', [Gears, Strobe, Warp])
def test_show_never_sends_a_black_frame(show_cls, pyramid, monkeypatch):
    """These shows clear the grid at the start of a frame, and used to send that to the lights."""
    model = pyramid.face.model
    sent = []
    monkeypatch.setattr(model, 'go', lambda: sent.append(bool(model.lit_by_universe())))

    for _ in islice(show_cls(pyramid).next_frame(), FRAMES):
        pyramid.go()  # as the show runner does
    assert len(sent) >= FRAMES
    assert all(sent)


def test_top_down_starts_at_the_first_row_with_lights(full_pyramid):
    """The top third of a large face has no panels."""
    next(TopDown(full_pyramid).next_frame())
    assert full_pyramid.face.model.lit_by_universe()


def test_cycle_hsv_reaches_second_half():
    """CycleHSV used to crash several thousand frames in. A tiny panel keeps this quick."""
    tiny = build_pyramid(lambda model: Pyramid([Face.build(model, [[0]], rows_per_panel=2)]))
    play(CycleHSV(tiny), 5000)


def test_fuck_your_burn_is_faster_at_a_higher_speed(pyramid):
    """Its speed used to be the time that each pair of letters stays, so a higher speed was slower."""
    longer_than_a_fade_step = 0.1  # seconds
    show = FuckYourBurn(pyramid)
    letter_times = (delay for delay in show.next_frame() if delay > longer_than_a_fade_step)
    assert next(letter_times) == LETTERS_TIME

    # Changed while it runs, as from the web page.
    knob = show.knobs.controls['Speed']
    for speed in (knob.max, knob.min, knob.default):
        show.knobs['Speed'] = speed
        assert next(letter_times) == LETTERS_TIME / speed


def test_random_shows_skips_debug_shows():
    names = {name for name, _ in islice(random_shows(), 2000)}
    assert 'Warp' in names
    assert 'IndexDebug' not in names
    assert 'DebugShow' not in names


def test_random_shows_avoids_recent_repeats():
    names = [name for name, _ in islice(random_shows(), 200)]
    assert all(a != b for a, b in pairwise(names))
