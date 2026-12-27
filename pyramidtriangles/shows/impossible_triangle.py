from math import exp, tau

from ..color import Hex
from ..grid import Pyramid
from ..patterns.motifs import beam
from ..patterns.spots import Spot
from . import HSVKnob, ValueKnob
from ._motif import MotifShow

COLORS = ('First Beam Color', 'Second Beam Color', 'Third Beam Color')
LAPS_PER_SECOND = 0.36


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
