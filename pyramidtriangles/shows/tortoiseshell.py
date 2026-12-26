from math import exp
from random import uniform
from typing import NamedTuple

from ..color import Hex
from ..grid import Pyramid
from . import HSVKnob
from ._motif import MotifShow, Rows

COLORS = ('First Color', 'Second Color', 'Third Color')
HEXAGONS_PER_SECOND = 1.5


class Place(NamedTuple):
    group: tuple[int, int]
    member: int  # 0 to 2, the place of the hexagon in its group


def place(hexagon: Rows) -> Place:
    """
    Puts a hexagon, given by its middle, in a group of three that touch each other.
    """
    # Count the hexagons in two directions from one near the middle of the panel. The directions are 60 degrees apart.
    bottom, left = hexagon.bottom - 3, hexagon.left - 4
    up = (left - bottom) // 3
    across = bottom + up

    # A group is a hexagon and its next neighbor in each direction.
    match (across - up) % 3:
        case 1:
            return Place((across - 1, up), 1)
        case 2:
            return Place((across, up - 1), 2)
        case _:
            return Place((across, up), 0)


def color_index(group: tuple[int, int]) -> int:
    """Picks one of three colors for a group, so that groups that touch have different ones."""
    across, _ = group  # enough, because going from a group to one it touches never changes this by a multiple of 3
    return across % 3


class Tortoiseshell(MotifShow):
    """Bishamon kikko, the pattern of joined hexagons on the armor of the Japanese guardian god Bishamonten."""

    @staticmethod
    def description() -> str:
        return 'light goes around groups of three hexagons'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 12):
        super().__init__(pyramid, frame_delay)
        self.places = [(spot, place(spot.hexagon)) for spot in self.spots]
        # Each group has its own pace, so that they drift apart and the picture doesn't repeat.
        self.paces = {where.group: uniform(0.85, 1.15) for _, where in self.places}

        self.knobs.register(COLORS[0], HSVKnob(default=Hex('#ffb01f')))
        self.knobs.register(COLORS[1], HSVKnob(default=Hex('#e0322f')))
        self.knobs.register(COLORS[2], HSVKnob(default=Hex('#1fa3a0')))

    def draw(self, time: float):
        colors = [self.knobs[name] for name in COLORS]

        for spot, (group, member) in self.places:
            since_lit = (time * HEXAGONS_PER_SECOND * self.paces[group] - member) % 3
            brightness = 0.36 + 0.64 * exp(-since_lit * 1.1)
            self.grid.set(spot.cell, colors[color_index(group)].scale(brightness))
