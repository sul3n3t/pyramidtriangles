from math import dist, sin

from ..color import Hex
from ..grid import Pyramid
from . import HSVKnob
from ._motif import MotifShow, Rows, Spot, blend, ease


def bird(spot: Spot) -> Rows:
    """
    Finds the middle cell of the bird that a cell belongs to.

    A bird is a pinwheel of seven cells: one in the middle, the three around it, and one more on the same side of each
    of those. Birds that point up and birds that point down fill the panel together, without gaps.
    """

    def is_middle(rows: Rows) -> bool:
        # The middles repeat every seven cells. These weights are what makes the pinwheels fit together.
        return (rows.bottom + 2 * rows.left + 4 * rows.right) % 7 == 0

    # Crossing a side of an up cell takes one row off, and crossing a side of a down cell adds one.
    step = 1 if spot.is_up else -1
    neighbors = [spot.rows.move(edge, -step) for edge in range(3)]
    arms = [neighbor.move((edge + 1) % 3, step) for edge, neighbor in enumerate(neighbors)]
    return next(rows for rows in (spot.rows, *neighbors, *arms) if is_middle(rows))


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
