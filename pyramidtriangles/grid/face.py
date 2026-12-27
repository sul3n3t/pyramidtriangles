from collections.abc import Iterable, MutableMapping
from itertools import chain
from typing import NamedTuple

from ..model import Model
from .cell import Cell, Orientation
from .geom import Address, Coordinate, Geometry, Universe
from .grid import Grid

PIXELS_PER_CELL: int = 8
PIXELS_IN_ROW_TURNAROUND: int = 11


class Panel(NamedTuple):
    """
    Panel represents an assembled panel in the pyramid frame.

    A Face contains a set of Panels. Panel isn't expected to be used often outside of that class.

    Every panel is built and wired the same way. One that points down is turned half way around, so its first cell is at
    the top right instead of the bottom left.
    """

    corner: Coordinate  # of the panel's first cell, on the face
    rows: int
    start: Address
    orientation: Orientation = Orientation.POINT_UP

    @property
    def geom(self) -> Geometry:
        """The panel's own shape, as if it stood alone and pointed up."""
        return Geometry(origin=Coordinate(0, 0), rows=self.rows)

    def on_face(self, coordinate: Coordinate) -> Coordinate:
        """Finds where a cell of the panel is on the face. `coordinate` is within `geom`."""
        # Turning the panel half way around reverses both directions, and an orientation is 1 or -1.
        return self.corner.adjust(x=coordinate.x * self.orientation, y=coordinate.y * self.orientation)

    def cells(self, within: Geometry) -> list[Cell]:
        """
        Generate the panel's cells. `within` is the overall Face's geometry.
        """

        cells = []
        addr = self.start

        for y in range(self.rows):
            row_cells = self._cells_in_row(within, y, addr)
            cells.extend(row_cells)

            last_address = max(chain.from_iterable(cell.addresses for cell in row_cells))
            addr = last_address.next

        return cells

    def _cells_in_row(self, within: Geometry, y: int, start: Address) -> list[Cell]:
        """
        The cells `y` rows from the panel's wide edge, in the order they are wired.

        The lights run along the row through the cells that point the same way as the panel, turn around, and come back
        through the others.
        """
        first, last = y, self.geom.width - 1 - y
        cells = self._run_of_cells(within, range(first, last + 1, 2), y, self.orientation, start)

        last_address = cells[-1].addresses[-1]
        first_address_after_gap = last_address.range(PIXELS_IN_ROW_TURNAROUND)[-1]
        way_back = range(last - 1, first, -2)
        cells.extend(self._run_of_cells(within, way_back, y, self.orientation.invert(), first_address_after_gap))

        return cells

    def _run_of_cells(
        self, within: Geometry, xs: Iterable[int], y: int, orientation: Orientation, start: Address
    ) -> list[Cell]:
        cells = []
        addr = start

        for x in xs:
            addrs = addr.range(PIXELS_PER_CELL)
            cells.append(Cell(self.on_face(Coordinate(x, y)), orientation, addrs, within, real=True))
            addr = addrs[-1].next

        return cells


# a spec for Face.build() corresponding to our real full pyramid sides
# [] nothing at the top, [1] one panel that points down in the middle, [0, 4] one in each bottom corner
FULL_FACE_SPEC = [[], [1], [0, 4]]


class Face(Grid):
    """
    Face is a side of the overall pyramid. It is a kind of Grid, so it can be used in the same way.

    A face is built from a specification (see `build()`).
    """

    _cells: MutableMapping[Coordinate, Cell]
    panels: list[Panel]
    geom: Geometry

    @classmethod
    def build(
        cls, model: Model, spec: list[list[int]], start: Address = Address(Universe(1, 1), 4), rows_per_panel: int = 11
    ) -> Face:
        """
        Build a Face from a panel placement spec.

        Each item in the spec is a list representing a row (of panels), starting from the top.
        [[], [], []]  # represents 3 empty rows

        Adding a position to the list places a panel there. Positions count the places for panels from left to right.
        Even ones point up and odd ones point down, so the rows have 1, 3, 5... places, just like the cells in a panel.
        [[0], [], [4]]  # represents 3 rows, with a panel at the top and one in the bottom right corner

        The spec also decides the addresses. Panels take their universes in order, from `start`, row by row from the
        bottom up and from left to right. Empty places use no universes.
        """

        overall_geom = Geometry(origin=Coordinate(0, 0), rows=(len(spec) * rows_per_panel))
        panel_rows: list[list[Panel]] = [[] for _ in spec]
        addr = start

        for r in reversed(range(len(spec))):
            for position in sorted(set(spec[r])):
                last = 2 * r
                if not 0 <= position <= last:
                    raise ValueError(f'panel position {position} does not fit in row {r}, which ends at {last}')

                panel = cls._place_panel(len(spec) - 1 - r, position, rows_per_panel, addr)
                panel_rows[r].append(panel)

                highest_universe = max(cell.highest_universe for cell in panel.cells(overall_geom))
                next_id = highest_universe.id + 1
                addr = Address(Universe(base=next_id, id=next_id), start.offset)

        return cls(model, overall_geom, chain.from_iterable(panel_rows))

    @staticmethod
    def _place_panel(rows_below: int, position: int, rows: int, start: Address) -> Panel:
        """
        Works out where a panel is, given how many rows of panels are below it and its position in its own row.

        `rows` is the number of rows of cells in each panel.
        """
        # Each row of cells starts one cell further right than the row below it, so each row of panels starts `rows`
        # cells further right. The bottom left corners of panels that point up are 2 * rows apart: 2 * rows - 1 cells in
        # the bottom row of a panel, and the tip of the panel between them that points down.
        bottom = rows_below * rows
        if position % 2 == 0:
            return Panel(Coordinate((rows_below + position) * rows, bottom), rows, start)

        tip = Coordinate((rows_below + position + 1) * rows - 1, bottom)
        return Panel(tip.adjust(x=rows - 1, y=rows - 1), rows, start, Orientation.POINT_DOWN)

    def __init__(self, model: Model, geom: Geometry, panels: Iterable[Panel]):
        self.model = model
        self.geom = geom
        self.panels = list(panels)
        self._cells = {}

        for panel in self.panels:
            for cell in panel.cells(geom):
                self._cells[cell.coordinate] = cell

    @property
    def cells(self) -> list[Cell]:
        return list(self._cells.values())

    def _cell(self, coordinate: Coordinate) -> Cell | None:
        return self._cells.get(coordinate)

    @property
    def next_address(self) -> Address:
        lowest_addr = min(min(cell.addresses) for cell in self.cells)
        highest_universe = max(cell.highest_universe for cell in self.cells)

        next_id = highest_universe.id + 1
        return Address(Universe(next_id, next_id), lowest_addr.offset)
