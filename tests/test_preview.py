"""Checks the GIFs that preview a show."""

from itertools import pairwise
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageSequence

from pyramidtriangles.preview import SHORTEST_FRAME, SPEEDS, Frame, draw, play, save_gif
from pyramidtriangles.shows import load_shows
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


def moving_light(count: int, delay: float) -> list[Frame]:
    """Lights a different cell in each frame, because Pillow joins frames that are the same."""
    colors = next(play(Warp, SECONDS)).colors
    return [Frame(colors | {cell: (255, 255, 255)}, delay) for cell in list(colors)[:count]]


def durations(path: Path) -> list[float]:
    """Returns how long each frame of a GIF is shown, in seconds."""
    with Image.open(path) as gif:
        return [frame.info['duration'] / 1000 for frame in ImageSequence.Iterator(gif)]


def test_gif_keeps_the_time_of_the_show(tmp_path):
    """A GIF counts in hundredths of a second, so rounding each delay alone would change the speed."""
    frames = moving_light(count=30, delay=1 / 15)
    save_gif(frames, tmp_path / 'show.gif')
    shown = durations(tmp_path / 'show.gif')
    assert len(shown) == len(frames)
    assert sum(shown) == pytest.approx(sum(frame.delay for frame in frames), abs=0.01)


def test_gif_leaves_out_frames_that_are_too_short(tmp_path):
    """Browsers slow down very short frames, which would make a fast show look slow."""
    frames = moving_light(count=100, delay=0.01)
    save_gif(frames, tmp_path / 'show.gif')
    shown = durations(tmp_path / 'show.gif')
    assert min(shown) >= SHORTEST_FRAME / 100
    assert sum(shown) == pytest.approx(sum(frame.delay for frame in frames), abs=SHORTEST_FRAME / 100)


def test_gif_of_a_slow_show_is_sped_up_and_says_so(tmp_path):
    speed = 4
    frames = moving_light(count=10, delay=1.0)
    save_gif(frames, tmp_path / 'normal.gif')
    save_gif(frames, tmp_path / 'fast.gif', speed)
    assert sum(durations(tmp_path / 'fast.gif')) == pytest.approx(sum(durations(tmp_path / 'normal.gif')) / speed)

    with Image.open(tmp_path / 'normal.gif') as normal, Image.open(tmp_path / 'fast.gif') as fast:
        assert ImageChops.difference(normal.convert('RGB'), fast.convert('RGB')).getbbox(), 'the speed is not shown'


def test_speeds_are_for_shows_that_exist():
    assert SPEEDS.keys() <= dict(load_shows()).keys()
