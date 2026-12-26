from math import exp, tau

from ..color import Hex
from ..grid import Pyramid
from . import HSVKnob, ValueKnob
from ._motif import MotifShow, Spot

COLORS = ('First Beam Color', 'Second Beam Color', 'Third Beam Color')
LAPS_PER_SECOND = 0.36


def beam(spot: Spot) -> int | None:
    """
    Tells which of the three beams a cell is on, or None for the hole in the middle.

    The triangle is two rings, each one cell wide. A beam is the outer ring along one side, then the inner ring along
    the next side. That is what makes the triangle impossible.
    """
    ring = min(spot.rows)
    if ring > 1:
        return None
    # A cell in a corner is on two sides of its ring. The outer ring gives it to one of them, and the inner ring to the
    # other, so that the two parts of each beam touch.
    neighbor = 1 if ring else 2
    side = next(n for n in range(3) if spot.rows[n] == ring and spot.rows[(n + neighbor) % 3] != ring)
    return (side - ring) % 3


def lap(spot: Spot) -> float:
    """Tells how far a light goes to reach a cell, in laps clockwise from the top. The inner ring is the second lap."""
    return (spot.angle / tau + 1 / 4) % 1 + min(spot.rows)


class ImpossibleTriangle(MotifShow):
    """The triangle that Oscar Reutersvärd drew in 1934, which can't be built."""

    @staticmethod
    def description() -> str:
        return 'a light needs two laps to get back to its start'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 15):
        super().__init__(pyramid, frame_delay)
        self.beams = [(spot, number, lap(spot)) for spot in self.spots if (number := beam(spot)) is not None]

        self.knobs.register(COLORS[0], HSVKnob(default=Hex('#ff5d8f')))
        self.knobs.register(COLORS[1], HSVKnob(default=Hex('#36c5f0')))
        self.knobs.register(COLORS[2], HSVKnob(default=Hex('#ffd23f')))
        self.knobs.register('Light Length', ValueKnob(default=0.3, min=0.1, max=1.0, step=0.1))  # in laps

    def draw(self, time: float):
        colors = [self.knobs[name] for name in COLORS]
        length = self.knobs['Light Length']

        self.grid.clear()
        for spot, number, position in self.beams:
            behind = (time * LAPS_PER_SECOND - position) % 2
            self.grid.set(spot.cell, colors[number].scale(0.42 + 0.58 * exp(-behind / length)))
