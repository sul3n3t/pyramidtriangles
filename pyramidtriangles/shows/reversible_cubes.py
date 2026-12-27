from ..color import Hex
from ..grid import Pyramid
from . import HSVKnob, ValueKnob
from ._motif import MotifShow, Spot, blend, ease

CYCLE = 6.0  # seconds to flip and flip back
FLIP_SPEED = 2.2  # a flip takes about half a second
COLORS = ('Light Side Color', 'Middle Side Color', 'Dark Side Color')


def sides(spot: Spot) -> tuple[int, int]:
    """
    Tells which side of a cube a cell is on, before and after the flip.

    A cube is a hexagon of six cells, and each of its three sides is two cells. Up cells stay on the same side. Down
    cells move to the side next to it, which turns the cube inside out.
    """
    middle = spot.hexagon
    offsets = [middle[edge] - spot.rows[edge] for edge in range(3)]
    if spot.is_up:
        side = offsets.index(1)
        return side, side
    edge = offsets.index(0)
    return (edge + 2) % 3, (edge + 1) % 3


class ReversibleCubes(MotifShow):
    """The cubes on ancient Greek floors, which quilters call tumbling blocks. They can be seen in two ways."""

    @staticmethod
    def description() -> str:
        return 'a wave turns stacked cubes inside out, and back again'

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 12):
        super().__init__(pyramid, frame_delay)
        self.sides = [(spot, *sides(spot)) for spot in self.spots]

        # Three clearly different brightnesses make the cubes look solid.
        self.knobs.register(COLORS[0], HSVKnob(default=Hex('#fff0c8')))
        self.knobs.register(COLORS[1], HSVKnob(default=Hex('#ff5a36')))
        self.knobs.register(COLORS[2], HSVKnob(default=Hex('#5a0f3c')))
        # Seconds between the flips of neighboring cubes. At 0 they all flip together.
        self.knobs.register('Wave', ValueKnob(default=0.1, min=0.0, max=0.3, step=0.05))

    def draw(self, time: float):
        colors = [self.knobs[name] for name in COLORS]
        wave = self.knobs['Wave']

        for spot, before, after in self.sides:
            # 0 at the right edge of the panel, and higher towards the left
            across = spot.hexagon.left - spot.hexagon.right + self.grid.row_count
            elapsed = (time - across * wave) % CYCLE
            if elapsed < CYCLE / 2:
                flipped = ease(elapsed * FLIP_SPEED)
            else:
                flipped = 1 - ease((elapsed - CYCLE / 2) * FLIP_SPEED)
            self.grid.set(spot.cell, blend(colors[before], colors[after], flipped))
