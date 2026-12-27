"""Checks the GIFs that preview a show."""

from itertools import pairwise

import pytest
from PIL import Image

from pyramidtriangles.preview import Frame, draw, play, save_gif
from pyramidtriangles.shows.random_cells import Random
from pyramidtriangles.shows.warp import Warp

PANEL_CELLS = 121
SECONDS = 2.0


def test_play_returns_every_cell_until_the_time_is_up():
    frames = list(play(Warp, SECONDS))
    assert sum(frame.delay for frame in frames) == pytest.approx(SECONDS)
    assert all(len(frame.colors) == PANEL_CELLS for frame in frames)
    assert any(before.colors != after.colors for before, after in pairwise(frames))


def test_play_repeats_with_the_same_seed():
    assert list(play(Random, SECONDS)) == list(play(Random, SECONDS))


def test_draw_shows_each_color():
    colors = next(play(Warp, SECONDS)).colors
    red, blue = (255, 0, 0), (0, 0, 255)
    colors = {cell: red if cell.is_up else blue for cell in colors}
    pixels = {color for _, color in draw(colors).getcolors(maxcolors=100_000)}
    assert {red, blue} <= pixels


def test_gif_keeps_the_time_of_the_show(tmp_path):
    """A GIF counts in hundredths of a second, so rounding each delay alone would change the speed."""
    colors = next(play(Warp, SECONDS)).colors
    cells = list(colors)
    delay = 1 / 15
    # A different cell is lit in each frame, because Pillow joins frames that are the same.
    frames = [Frame(colors | {cell: (255, 255, 255)}, delay) for cell in cells[:30]]
    path = tmp_path / 'show.gif'
    save_gif(frames, path)

    with Image.open(path) as gif:
        assert gif.n_frames == len(frames)
        total = 0
        for i in range(gif.n_frames):
            gif.seek(i)
            total += gif.info['duration']
    assert total / 1000 == pytest.approx(delay * len(frames), abs=0.01)
