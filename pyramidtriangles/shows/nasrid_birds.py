from math import dist, sin

from ..color import Hex
from ..grid import Pyramid
from ..patterns.blending import blend, ease
from ..patterns.motifs import bird
from . import HSVKnob
from ._motif import MotifShow


class NasridBirds(MotifShow):
    """The pajarita, or little bird, a swirl on tiles in the Alhambra. This version has straight edges."""

    @staticmethod
    def description() -> str:
        return 'ripples make birds and background trade places'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 12):
        super().__init__(pyramid, frame_delay)
        self.birds = [(spot, bird(spot)) for spot in self.spots]

        self.knobs.register('Up Color', HSVKnob(default=Hex('#0fb5c9')))
        self.knobs.register('Up Ripple Color', HSVKnob(default=Hex('#ffb648')))
        self.knobs.register('Down Color', HSVKnob(default=Hex('#e8f6ff')))
        self.knobs.register('Down Ripple Color', HSVKnob(default=Hex('#0a4fd0')))

    def draw(self, time: float):
        up, up_ripple, down, down_ripple = (
            self.knobs[f'{part} Color'] for part in ('Up', 'Up Ripple', 'Down', 'Down Ripple')
        )

        for spot, middle in self.birds:
            distance = dist(middle, (3, 3, 3))  # from the middle of the panel
            ripple = ease(0.5 + 1.5 * sin(time * 1.1 - distance * 0.55))
            points_up = sum(middle) == self.grid.row_count - 1  # see Rows
            start, end = (up, up_ripple) if points_up else (down, down_ripple)
            self.grid.set(spot.cell, blend(start, end, ripple))
