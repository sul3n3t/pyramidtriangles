from math import atan2, cos, hypot, sin, tau

from ..color import Hex
from ..grid import Pyramid
from ..patterns.blending import blend, ease
from ..patterns.spots import Spot
from . import HSVKnob
from ._motif import MotifShow

FROM_MIDDLE = 2.75  # cells from the middle of the panel to the middle of each spiral
ARM_SPACING = 2.5  # cells from one turn of a spiral to the next


def winding(spot: Spot) -> float:
    """
    Tells how far along its spiral a cell is, as an angle in radians. The cell belongs to the nearest of the three.
    """
    found = []
    for spiral in range(3):
        direction = spiral * tau / 3 - tau / 4  # the first one is straight up
        x = spot.x - FROM_MIDDLE * cos(direction)
        y = spot.y - FROM_MIDDLE * sin(direction)
        distance = hypot(x, y)
        found.append((distance, atan2(y, x) - direction + distance * tau / ARM_SPACING))
    # Cells between two spirals are equally near to both, apart from rounding. The first one gets those.
    _, angle = min(found, key=lambda spiral: round(spiral[0], 6))
    return angle


class TripleSpiral(MotifShow):
    """The three joined spirals carved in the Newgrange tomb in Ireland, more than 5,000 years ago."""

    @staticmethod
    def description() -> str:
        return 'three spirals wind together'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 15):
        super().__init__(pyramid, frame_delay)
        self.windings = [(spot, winding(spot)) for spot in self.spots]

        self.knobs.register('Spiral Color', HSVKnob(default=Hex('#ffe2ae')))
        self.knobs.register('Background Color', HSVKnob(default=Hex('#2b1208')))

    def draw(self, time: float):
        spiral, background = self.knobs['Spiral Color'], self.knobs['Background Color']

        for spot, angle in self.windings:
            self.grid.set(spot.cell, blend(background, spiral, ease(0.5 + 0.9 * cos(angle - time * 2))))
