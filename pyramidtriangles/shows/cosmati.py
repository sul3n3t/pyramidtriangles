from math import sin

from ..color import Hex
from ..grid import Pyramid
from . import HSVKnob
from ._motif import MotifShow, Rows, blend, ease

CYCLE = 12.0  # seconds from one solid triangle to the next
CUT_EVERY = 1.1  # seconds between one size of hole and the next
SLIDE_AFTER = 5.0  # seconds until the colors start to move inwards
SLIDE_EVERY = 1.4  # seconds for each color to reach the next size of hole

FRAME = 0  # the cells around the edge
SOLID = 4  # the cells that are never cut out


def cut(rows: Rows, height: int) -> int:
    """
    Tells which cut removes a cell from the triangle inside a frame one cell wide.

    A cut takes the middle out of a triangle and leaves three of half the height, which are cut next. The triangle in
    the frame is 8 rows high, so there are three cuts: 4, 2 and 1 rows. Returns 1 to 3, or FRAME or SOLID.
    """
    if min(rows) == 0:
        return FRAME
    rows = Rows(*(n - 1 for n in rows))

    level = 1
    half = (height - 3) // 2  # the frame takes a row from each of the three sides
    while half:
        # A cell in one of the three corner triangles is at least half the height from the edge opposite.
        corner = next((edge for edge in range(3) if rows[edge] >= half), None)
        if corner is None:
            return level
        rows = rows.move(corner, -half)
        half //= 2
        level += 1
    return SOLID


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
