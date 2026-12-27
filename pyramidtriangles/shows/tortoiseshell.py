from math import exp
from random import uniform

from ..color import Hex
from ..grid import Pyramid
from ..patterns.motifs import color_index, place
from . import HSVKnob
from ._motif import MotifShow

COLORS = ('First Color', 'Second Color', 'Third Color')
HEXAGONS_PER_SECOND = 1.5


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
