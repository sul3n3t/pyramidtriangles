from math import tau

from ..color import Hex
from ..grid import Pyramid
from ..patterns.blending import blend, ease
from . import HSVKnob
from ._motif import MotifShow

TURN_SPEED = 0.9  # radians a second
BEND = 0.42  # radians that a comma bends for each cell away from the middle


class ThreeCommas(MotifShow):
    """Mitsudomoe, the swirl of three commas on Japanese shrines, drums and family crests."""

    @staticmethod
    def description() -> str:
        return 'a swirl of three commas turns'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 15):
        super().__init__(pyramid, frame_delay)

        self.knobs.register('Comma Color', HSVKnob(default=Hex('#ff3b30')))
        self.knobs.register('Center Color', HSVKnob(default=Hex('#ffd0b0')))
        self.knobs.register('Background Color', HSVKnob(default=Hex('#1a0410')))

    def draw(self, time: float):
        comma, center, background = (self.knobs[f'{part} Color'] for part in ('Comma', 'Center', 'Background'))

        for spot in self.spots:
            # How far the cell is through its third of the circle, from 0 to 1. A comma covers the first part of it.
            across = (spot.angle + time * TURN_SPEED - spot.radius * BEND) % (tau / 3) / (tau / 3)
            width = 0.72 - spot.radius * 0.055  # narrower towards the tail
            on_comma = ease(across / 0.1) * ease((width - across) / 0.14)  # with soft edges
            if spot.radius < 0.4:
                on_comma = 0.0  # the middle cell, where the three commas meet
            self.grid.set(spot.cell, blend(background, blend(center, comma, spot.radius / 3), on_comma))
