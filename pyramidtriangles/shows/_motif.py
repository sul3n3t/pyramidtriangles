"""
Shared parts of the shows that draw a classical triangular motif.

The motifs and their sources are collected at https://claude.ai/artifact/6uyVcE6nCTTBR3gqCY4wt5

The name of this file starts with an underscore so that it isn't loaded as a show.
"""

from abc import abstractmethod
from collections.abc import Generator
from math import atan2, hypot, sqrt
from typing import NamedTuple

from ..color import RGB, Color
from ..grid import Cell, Grid, Pyramid
from . import Show, ValueKnob


class Rows(NamedTuple):
    """
    A place on the panel, as how many rows it is from the bottom, left and right edges.

    For a cell, these are the whole rows between it and each edge. On a panel of 11 rows they add up to 10 if the cell
    points up, and 9 if it points down. For a point where cells meet, they add up to 11. Turning the panel by a third
    of a circle only moves the three numbers around, which makes three-sided shapes easy to describe.
    """

    bottom: int
    left: int
    right: int

    def move(self, edge: int, rows: int) -> Rows:
        """Returns the place this many rows further from one edge (0 to 2, in the order above)."""
        return self._replace(**{self._fields[edge]: self[edge] + rows})


class Spot(NamedTuple):
    """
    A cell, and where it is on the panel.
    """

    cell: Cell
    rows: Rows
    # From the middle of the panel to the middle of the cell, where a cell is 1 wide. y points down.
    x: float
    y: float

    @property
    def is_up(self) -> bool:
        return self.cell.is_up

    @property
    def radius(self) -> float:
        return hypot(self.x, self.y)

    @property
    def angle(self) -> float:
        """Clockwise from the right, in radians from -pi to pi."""
        return atan2(self.y, self.x)

    @property
    def points(self) -> list[Rows]:
        """The three corners of the cell."""
        if self.is_up:
            return [self.rows.move(edge, 1) for edge in range(3)]
        return [Rows(*(n + 1 for n in self.rows)).move(edge, -1) for edge in range(3)]

    @property
    def hexagon(self) -> Rows:
        """
        The middle of the hexagon that the cell belongs to, when hexagons of six cells cover the panel.

        Every third point is the middle of a hexagon, so each cell has exactly one at its corners.
        """
        return next(point for point in self.points if (point.left - point.bottom) % 3 == 1)


def spots(grid: Grid) -> list[Spot]:
    """Finds where each cell of a panel is. This doesn't use `cell.position`, which counts from the top of the face."""
    height = sqrt(3) / 2  # of a cell
    found = []
    for cell in grid.cells:
        x, y = cell.coordinate
        column = x - y
        row = grid.row_count - 1 - y
        rows = Rows(y, column // 2, (2 * row - column) // 2)
        # The middle of a triangle is a third of its height above its base.
        middle = row + (2 / 3 if cell.is_up else 1 / 3)
        found.append(Spot(cell, rows, (column - row) / 2, (middle - grid.row_count * 2 / 3) * height))
    return found


def ease(amount: float) -> float:
    """Limits an amount to [0, 1], and makes it start and stop gently."""
    amount = min(max(amount, 0.0), 1.0)
    return amount * amount * (3 - 2 * amount)


def blend(start: Color, end: Color, amount: float) -> Color:
    """Mixes two colors. An amount of 0 is all `start`, and 1 is all `end`."""
    amount = min(max(amount, 0.0), 1.0)
    if amount == 0:
        return start
    if amount == 1:
        return end
    return RGB(*(a + (b - a) * amount for a, b in zip(start.rgb, end.rgb, strict=True)))


class MotifShow(Show, disable=True):
    """
    Base class for a show that draws the whole panel again for each frame, from the time alone.

    A subclass implements `draw`, and gets a knob for its speed.
    """

    speed_name = 'Speed'
    speed_knob = ValueKnob(default=1.0, min=0.25, max=3.0, step=0.25)

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1 / 12):
        self.grid = pyramid.panel
        self.frame_delay = frame_delay
        self.spots = spots(self.grid)
        self.knobs.register(self.speed_name, self.speed_knob)

    @abstractmethod
    def draw(self, time: float):
        """Sets the color of every cell. `time` is in seconds, multiplied by the speed knob."""
        ...

    def next_frame(self) -> Generator[float]:
        time = 0.0
        while True:
            self.draw(time)
            yield self.frame_delay
            # Added up frame by frame, so that a new speed doesn't make the picture jump.
            time += self.frame_delay * self.knobs[self.speed_name]
