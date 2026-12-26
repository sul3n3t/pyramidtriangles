from math import hypot, sin, tau
from typing import NamedTuple

from ..color import Hex
from ..grid import Pyramid
from . import HSVKnob
from ._motif import MotifShow, Rows, Spot, blend, ease

CYCLE = 8.0  # seconds from one opening of a star to the next
SPREAD = 0.4  # seconds for the opening to spread by one row


class Leaf(NamedTuple):
    star: Rows  # the middle of the star
    is_tip: bool


def leaf(spot: Spot) -> Leaf | None:
    """
    Finds the star that a cell belongs to, or None if it is between the stars.

    A star has 12 cells: six around the middle, and a tip on each of those.
    """

    def is_star(point: Rows) -> bool:
        return point.bottom % 3 == 1 and point.left % 3 == 2

    for point in spot.points:
        if is_star(point):
            return Leaf(point, is_tip=False)

    for edge in range(3):
        # A tip points away from the middle of its star, which is past the opposite side of the cell.
        if spot.is_up:
            middle = Rows(*(n + 1 for n in spot.rows)).move(edge, -2)
        else:
            middle = spot.rows.move(edge, 2)
        if is_star(middle):
            return Leaf(middle, is_tip=True)
    return None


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
