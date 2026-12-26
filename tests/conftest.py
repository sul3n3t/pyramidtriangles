from collections import defaultdict
from typing import NamedTuple

import pytest

from pyramidtriangles.grid import Pyramid
from pyramidtriangles.grid.geom import CHANNELS_PER_PIXEL
from pyramidtriangles.model.sacn_model import allocate_universes
from pyramidtriangles.playlist import Playlist


class Converted(NamedTuple):
    """A color that has been scaled to the brightness and converted already."""

    rgbw256: tuple

    def scale(self, factor):
        return self


class RecordingModel:
    """
    Model that keeps DMX data in memory, and is as strict about colors and addresses as the hardware.
    """

    def __init__(self):
        self.brightness = 1.0
        self.universes = {}
        self.frames = 0
        self.stopped = False

    def activate(self, cells):
        self.universes = allocate_universes(cells)

    def stop(self):
        self.stopped = True

    def set(self, cell, addr, color):
        channels = self.universes[addr.universe.id]
        for i, value in enumerate(color.scale(self.brightness).rgbw256):
            assert 0 <= value < 256, f'bad channel value {value}'
            assert addr.offset + i < len(channels), f'{addr} is outside its universe'
            channels[addr.offset + i] = value

    def fill(self, runs, color):
        color = Converted(color.scale(self.brightness).rgbw256)
        for cell, address, length in runs:
            for i in range(length):
                self.set(cell, address._replace(offset=address.offset + i * CHANNELS_PER_PIXEL), color)

    def go(self):
        self.frames += 1

    def at(self, addr) -> tuple:
        """The RGBW value last set at an address."""
        return tuple(self.universes[addr.universe.id][addr.offset : addr.offset + 4])

    def lit_by_universe(self) -> dict:
        """Counts non-zero channels in each universe that has any."""
        lit = defaultdict(int)
        for universe, channels in self.universes.items():
            if count := sum(c > 0 for c in channels):
                lit[universe] = count
        return dict(lit)


def build_pyramid(build) -> Pyramid:
    model = RecordingModel()
    pyramid = build(model)
    model.activate(pyramid.cells)
    return pyramid


@pytest.fixture
def pyramid():
    """One panel, which is what go_tri.py runs."""
    return build_pyramid(Pyramid.build_single)


@pytest.fixture
def full_pyramid():
    """Three faces and seven panels, as on the art car."""
    return build_pyramid(Pyramid.build)


@pytest.fixture
def playlist():
    Playlist.setup_database()
    p = Playlist()
    p.clear()
    yield p
    p.clear()
