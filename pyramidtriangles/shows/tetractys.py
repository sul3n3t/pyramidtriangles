from math import exp

from ..color import Hex
from ..grid import Pyramid
from . import HSVKnob, ValueKnob
from ._motif import MotifShow, Rows, Spot, blend

BAR = 4  # beats
SPACING = 3  # rows between the middles of neighboring triangles
WHITE = Hex('#ffffff')
FADE = 1.7  # how fast a triangle fades after it strikes


def triangle(spot: Spot) -> Rows | None:
    """
    Finds the middle cell of the triangle that a cell belongs to, or None if it is between the triangles.

    Each triangle is a down-pointing cell and the three cells around it.
    """
    middles = [spot.rows.move(edge, -1) for edge in range(3)] if spot.is_up else [spot.rows]
    return next((middle for middle in middles if all(n % SPACING == 0 for n in middle)), None)


class Tetractys(MotifShow):
    """
    The ten points of the Pythagoreans, in rows of 1, 2, 3 and 4.

    The Pythagoreans read musical intervals in the rows, so each row strikes as many times a bar as it has triangles.
    """

    speed_name = 'Beats per Minute'
    speed_knob = ValueKnob(default=60, min=30, max=180, step=5)

    @staticmethod
    def description() -> str:
        return 'rows of 1, 2, 3 and 4 triangles strike 1, 2, 3 and 4 times a bar'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 15):
        super().__init__(pyramid, frame_delay)
        self.triangles = [(spot, triangle(spot)) for spot in self.spots]

        self.knobs.register('Row 1 Color', HSVKnob(default=Hex('#ffffff')))
        self.knobs.register('Row 2 Color', HSVKnob(default=Hex('#4fb8ff')))
        self.knobs.register('Row 3 Color', HSVKnob(default=Hex('#7a5cff')))
        self.knobs.register('Row 4 Color', HSVKnob(default=Hex('#ff4fa3')))
        self.knobs.register('Background Color', HSVKnob(default=Hex('#060a1f')))

    def draw(self, time: float):
        beats = time / 60  # `time` is multiplied by the beats per minute
        background = self.knobs['Background Color']

        for spot, middle in self.triangles:
            if middle is None:
                self.grid.set(spot.cell, background)
                continue

            row = 4 - middle.bottom // SPACING  # counts from 1 at the top, so it is also the number of triangles
            # Rounded, because adding up many frames leaves a tiny error that could delay some rows by a frame.
            strikes = round(beats * row / BAR, 6)
            since_strike = strikes % 1 * BAR / row
            color = self.knobs[f'Row {row} Color']
            bright = color if spot.is_up else blend(color, WHITE, 0.6)
            self.grid.set(spot.cell, blend(color.scale(0.2), bright, exp(-since_strike * FADE)))
