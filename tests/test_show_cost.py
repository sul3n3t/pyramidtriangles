"""Checks that shows don't spend time on work that never reaches the lights."""

from itertools import islice

from pyramidtriangles.shows.left_to_right import LeftToRight
from pyramidtriangles.shows.Waves import Waves

FRAMES = 60


def test_left_to_right_sends_only_finished_frames(pyramid):
    """It used to send after every pixel, which made it slow to start."""
    assert len(list(islice(LeftToRight(pyramid).next_frame(), FRAMES))) == FRAMES
    assert pyramid.face.model.frames == 0  # the show runner sends each frame


def test_waves_draws_each_cell_once(pyramid, monkeypatch):
    """It used to work out a color for many places that are off the panel."""
    drawn = []
    monkeypatch.setattr(pyramid.panel, 'set', lambda coordinate, color: drawn.append(coordinate))
    next(Waves(pyramid).next_frame())
    assert sorted(drawn) == sorted(pyramid.panel)
