from math import sin

from ..color import Hex
from ..grid import Pyramid
from . import HSVKnob
from ._motif import MotifShow, Spot, blend

SCALE_ROWS = 2


def on_scale(spot: Spot) -> bool:
    """Tells if a cell is on a scale, which is an upright triangle two rows high, or in a gap between scales."""
    # Rows left over after counting whole scales from each edge. The scales are moved by one row, to center them.
    left_over = sum((n - 1) % SCALE_ROWS for n in spot.rows)
    return left_over == (SCALE_ROWS - 1 if spot.is_up else SCALE_ROWS - 2)


class Scales(MotifShow):
    """Uroko, the Japanese pattern of fish or snake scales. It is worn on stage by women who turn into snakes."""

    @staticmethod
    def description() -> str:
        return 'a snake slithers under its scales'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 12):
        super().__init__(pyramid, frame_delay)
        self.scales = [(spot, on_scale(spot)) for spot in self.spots]

        self.knobs.register('Scale Color', HSVKnob(default=Hex('#00c2a0')))
        self.knobs.register('Gap Color', HSVKnob(default=Hex('#052e3a')))
        self.knobs.register('Glint Color', HSVKnob(default=Hex('#eafff2')))

    def draw(self, time: float):
        scale, gap, glint = (self.knobs[f'{part} Color'] for part in ('Scale', 'Gap', 'Glint'))

        for spot, is_scale in self.scales:
            row = self.grid.row_count - 1 - spot.rows.bottom
            # The body is a wave down the panel. It is full brightness near the middle of the wave.
            middle = 2.6 * sin(row * 0.55 - time * 1.7)
            body = min(max(1.25 - abs(spot.x - middle) / 3.2, 0.0), 1.0)

            if is_scale:
                shine = (0.5 + 0.5 * sin(row * 1.1 - time * 4)) ** 6  # the power makes the glints narrow
                color = blend(scale.scale(0.22 + 0.78 * body), glint, shine * body * 0.85)
            else:
                color = gap.scale(0.5 + 0.5 * body)
            self.grid.set(spot.cell, color)
