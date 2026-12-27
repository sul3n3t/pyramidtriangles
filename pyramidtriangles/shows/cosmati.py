from math import sin

from ..color import Hex
from ..grid import Pyramid
from ..patterns.blending import blend, ease
from ..patterns.motifs import FRAME, SOLID, cut
from . import HSVKnob
from ._motif import MotifShow

CYCLE = 12.0  # seconds from one solid triangle to the next
CUT_EVERY = 1.1  # seconds between one size of hole and the next
SLIDE_AFTER = 5.0  # seconds until the colors start to move inwards
SLIDE_EVERY = 1.4  # seconds for each color to reach the next size of hole


class Cosmati(MotifShow):
    """The floors of medieval Roman churches, where triangles are cut into smaller and smaller triangles."""

    @staticmethod
    def description() -> str:
        return 'a triangle splits into smaller ones, then colors fall into it'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 10):
        super().__init__(pyramid, frame_delay)
        self.cuts = [(spot, cut(spot.rows, self.grid.row_count)) for spot in self.spots]

        self.knobs.register('Triangle Color', HSVKnob(default=Hex('#8e1230')))
        self.knobs.register('Large Hole Color', HSVKnob(default=Hex('#0f7a55')))
        self.knobs.register('Medium Hole Color', HSVKnob(default=Hex('#ffb52e')))
        self.knobs.register('Small Hole Color', HSVKnob(default=Hex('#fff1dc')))

    def draw(self, time: float):
        solid = self.knobs['Triangle Color']
        holes = [self.knobs[f'{size} Hole Color'] for size in ('Large', 'Medium', 'Small')]

        elapsed = time % CYCLE
        steps, progress = divmod(max(0.0, elapsed - SLIDE_AFTER) / SLIDE_EVERY, 1)
        slide = ease(progress * 1.6)  # done early, so that each step ends with a rest

        for spot, level in self.cuts:
            if level == FRAME:
                # Three bright patches walk around the frame.
                color = holes[1].scale(0.45 + 0.3 * sin(spot.angle * 3 + time * 1.5))
            elif level == SOLID:
                color = solid
            else:
                before = holes[(level - 1 - int(steps)) % 3]
                after = holes[(level - 2 - int(steps)) % 3]
                is_open = ease(elapsed - level * CUT_EVERY + 0.4) * ease(CYCLE - elapsed)
                color = blend(solid, blend(before, after, slide), is_open)
            self.grid.set(spot.cell, color)
