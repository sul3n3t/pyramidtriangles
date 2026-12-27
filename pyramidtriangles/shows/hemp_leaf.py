from math import hypot, sin, tau

from ..color import Hex
from ..grid import Pyramid
from ..patterns.blending import blend, ease
from ..patterns.motifs import leaf
from . import HSVKnob
from ._motif import MotifShow

CYCLE = 8.0  # seconds from one opening of a star to the next
SPREAD = 0.4  # seconds for the opening to spread by one row


class HempLeaf(MotifShow):
    """Asanoha, the Japanese pattern of stars that look like hemp leaves."""

    @staticmethod
    def description() -> str:
        return 'stars open one after another, and close again'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 12):
        super().__init__(pyramid, frame_delay)
        self.leaves = [(spot, leaf(spot)) for spot in self.spots]

        self.knobs.register('Center Color', HSVKnob(default=Hex('#ffffff')))
        self.knobs.register('Petal Color', HSVKnob(default=Hex('#d9b3ff')))
        self.knobs.register('Tip Color', HSVKnob(default=Hex('#8d5bff')))
        self.knobs.register('Background Color', HSVKnob(default=Hex('#150733')))

    def draw(self, time: float):
        center, petal, tip, background = (
            self.knobs[f'{part} Color'] for part in ('Center', 'Petal', 'Tip', 'Background')
        )
        gap = blend(background, tip, 0.25 * ease(sin(time * tau / CYCLE) * 2))

        for spot, found in self.leaves:
            if found is None:
                self.grid.set(spot.cell, gap)
                continue

            # The first star to open is the one nearest the middle of the panel.
            distance = hypot(found.star.bottom - 4, found.star.left - 3.5)
            age = (time - distance * SPREAD) % CYCLE
            closing = ease(CYCLE - 0.6 - age)
            if found.is_tip:
                color = blend(background, tip, ease((age - 0.9) * 1.8) * closing)
            else:
                color = blend(background, blend(center, petal, ease(age - 1)), ease(age * 1.8) * closing)
            self.grid.set(spot.cell, color)
