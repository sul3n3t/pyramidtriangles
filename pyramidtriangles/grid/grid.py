from abc import abstractmethod
from collections.abc import Callable, Iterable, Iterator, Mapping
from functools import cached_property
from itertools import chain
from logging import getLogger
from typing import NamedTuple

from ..color import HSV
from ..model import DisplayColor, Model, Run
from .cell import Cell, Direction, Orientation
from .geom import Address, Coordinate, Geometry, Position

logger = getLogger(__name__)

BLACK = HSV(0, 0, 0)

type Location = Coordinate | Position
type Query = Callable[..., Iterable[Cell]]
type Selector = Location | Cell | Iterable[Cell] | Query


class Pixel(NamedTuple):
    """
    Pixel represents a pixel within a mini-triangle (Cell).

    The color of a Pixel can be set directly with `pixel(HSV(1,.5,.5))`.
    However, most shows actually want to set the color of a cell. Pixels are diffused within cells,
    so the effect of lighting individual pixels may not be visible.
    """

    cell: Cell
    address: Address
    model: Model

    def set(self, color: DisplayColor):
        self.model.set(self.cell, self.address, color)

    def __call__(self, color: DisplayColor):
        self.set(color)


class Grid(Mapping[Location, Cell]):
    """
    Grid represents our triangular cells in a coordinate system.
    It maps from a location, like Coordinate(x,y) to a mini-triangle Cell.

    Grid is a super class and may be implemented by a single panel, or an entire side of the pyramid (a face).

    As a mapping of locations to cells, here are some examples of how to use a grid.

    # Get row count
    grid.row_count == 11
    # Get cell count
    len(grid)

    # Set all cells in the grid to a single color
    grid.clear(HSV(1,.5,.5))
    # Or set all cells to zero
    grid.clear()

    # Select a cell by location
    grid[Coordinate(4,3)] or grid.select(Coordinate(4,3))
    grid[Position(0,5)] or grid.select(Position(0,5))
    grid[42] or grid.select(42)  # cell id 42

    # Set a cell by location
    grid.set(Coordinate(4,3), HSV(.5,.2,.5))
    grid.set(Position(0,5), HSV(.5,.2,.5))
    grid.set(42, HSV(.5,.2,.5))  # cell id 42

    # Select multiple cells
    grid.select([Coordinate(4,3), Position(0,5)])

    # Set multiple cells
    grid.set([Coordinate(4,3), Position(0,5)], HSV(.5,.2,.5))

    # Flush the grid's color data to the underlying model
    grid.go()
    """

    geom: Geometry
    model: Model

    @property
    def row_count(self) -> int:
        return self.geom.rows

    @property
    @abstractmethod
    def cells(self) -> list[Cell]:
        raise NotImplementedError

    @abstractmethod
    def _cell(self, coordinate: Coordinate) -> Cell | None:
        raise NotImplementedError

    def select(self, sel: Selector) -> Iterable[Cell]:
        """
        Select cells within the grid.

        The selector `sel` may be a query (like `inset(1)`), a Coordinate,
        a Position, or a list thereof.
        """
        match sel:
            case int() | Coordinate() | Position():
                # Shows often draw past the edge, so skip a location off the grid without the cost of an exception.
                cell = self._find(sel)
                return [] if cell is None else [cell]
            case Cell():
                return [sel]
            case Iterable() if not isinstance(sel, str):
                return chain.from_iterable([self.select(s) for s in sel])
            case _ if callable(sel):
                return list(sel(self))
            case _:
                raise TypeError(f'invalid Cell selector {sel!r}')

    def pixels(self, sel: Selector, direction: Direction = Direction.NATURAL) -> Iterator[Pixel]:
        """
        Yield the settable pixels of one or more cells.
        """

        for cell in self.select(sel):
            for addr in cell.pixel_addresses(direction):
                yield Pixel(cell, addr, self.model)

    def set(self, sel: Selector, color: DisplayColor):
        self.model.fill((run for cell in self.select(sel) for run in self._runs(cell)), color)

    @cached_property
    def insets(self) -> dict[int, list[Cell]]:
        """
        The insets that the `inset` selector has found so far, by distance. A grid's cells never change.

        An inset is a ring of cells in the shape of a triangle, `distance` cells in from the grid's edges. Distance 0 is
        the outer edge itself.
        """
        return {}

    @cached_property
    def _run_cache(self) -> dict[Coordinate, tuple[Cell, list[Run]]]:
        return {}

    def _runs(self, cell: Cell) -> list[Run]:
        """
        The pixels that `set` changes for a cell, as runs of neighboring addresses.

        They never change, so they are worked out once.
        """
        cached_cell, runs = self._run_cache.get(cell.coordinate, (None, []))
        # A cell from another grid can have the same coordinate, but other addresses.
        if cached_cell is not cell:
            # Join each pixel to the run before it if their addresses touch. A cell usually becomes one run on each
            # panel that shows it, or two where the cell continues in the next universe.
            runs = []
            for pixel in self.pixels(cell):
                if runs and runs[-1].end == pixel.address:
                    runs[-1] = runs[-1]._replace(length=runs[-1].length + 1)
                else:
                    runs.append(Run(pixel.cell, pixel.address, 1))
            self._run_cache[cell.coordinate] = (cell, runs)
        return runs

    def clear(self, color: DisplayColor = BLACK):
        """
        Set every cell to one color, black by default.

        Nothing is sent until `go()` or the end of the frame. Sending here would flash black before the show draws.
        """
        self.set(self.cells, color)

    def go(self):
        """
        Flush the underlying model (render its current state).
        """
        self.model.go()

    def _normalize_location(self, loc: Location) -> Coordinate:
        if isinstance(loc, Coordinate):
            return loc
        if isinstance(loc, Position):
            return Coordinate.from_pos(loc, self.geom)
        raise TypeError(f'invalid Grid location {loc!r}')

    def _find(self, loc: Location) -> Cell | None:
        """Returns the cell at a location, or None if it is off the grid."""
        coordinate = self._normalize_location(loc)
        cell = self._cell(coordinate)
        if cell is None and coordinate in self.geom:
            # Imaginary cell, in the empty space between panels. Every row starts with a cell that points up at x == y,
            # and then they alternate.
            points_up = (coordinate.x - coordinate.y) % 2 == 0
            orientation = Orientation.POINT_UP if points_up else Orientation.POINT_DOWN
            return Cell(coordinate, orientation, [], self.geom, real=False)
        return cell

    def __getitem__(self, loc: Location) -> Cell:
        cell = self._find(loc)
        if cell is None:
            raise KeyError(f'{loc} is not within {self.geom}')
        return cell

    def __contains__(self, loc: Location) -> bool:
        return self._find(loc) is not None

    def __iter__(self):
        return (cell.coordinate for cell in self.cells)

    def __len__(self) -> int:
        return len(self.cells)

    def __repr__(self):
        return f'<{Grid.__name__} {self.row_count=} {self.model=}>'
