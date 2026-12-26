from abc import abstractmethod
from collections.abc import Callable, Iterable, Iterator, Mapping
from functools import cached_property
from itertools import chain
from logging import getLogger
from typing import NamedTuple

from ..color import HSV
from ..model import DisplayColor, Model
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


class _ConvertedColor:
    """
    Remembers a color's converted values, so that setting many pixels to one color converts it only once.

    Only use it within one `Grid.set` call, because colors are mutable and later changes to the original aren't seen.
    """

    def __init__(self, color: DisplayColor):
        self._color = color
        self._scaled: dict[float, DisplayColor] = {}

    def scale(self, factor: float) -> DisplayColor:
        if factor not in self._scaled:
            self._scaled[factor] = _ConvertedColor(self._color.scale(factor))
        return self._scaled[factor]

    @cached_property
    def rgb256(self) -> tuple[int, int, int]:
        return self._color.rgb256

    @cached_property
    def rgbw256(self) -> tuple[int, int, int, int]:
        return self._color.rgbw256

    @property
    def hsv(self) -> tuple[float, float, float]:
        return self._color.hsv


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
        if isinstance(sel, (int, Coordinate, Position)):
            try:
                cells = [self[sel]]
            except KeyError:
                # FIXME(lyra): Face is sparse; coordinates not on a panel don't have a corresponding Cell
                cells = []
        elif isinstance(sel, Cell):
            cells = [sel]
        elif isinstance(sel, Iterable) and not isinstance(self, str):
            cells = chain.from_iterable([self.select(s) for s in sel])
        elif callable(sel):
            cells = list(sel(self))
        else:
            raise TypeError(f'invalid Cell selector {sel!r}')

        return cells

    def pixels(self, sel: Selector, direction: Direction = Direction.NATURAL) -> Iterator[Pixel]:
        """
        Yield the settable pixels of one or more cells.
        """

        for cell in self.select(sel):
            for addr in cell.pixel_addresses(direction):
                yield Pixel(cell, addr, self.model)

    def set(self, sel: Selector, color: DisplayColor):
        color = _ConvertedColor(color)
        for pixel in self.pixels(sel):
            pixel.set(color)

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

    def __getitem__(self, loc: Location) -> Cell:
        coordinate = self._normalize_location(loc)
        cell = self._cell(coordinate)

        if cell is None:
            if coordinate not in self.geom:
                raise KeyError(f'{coordinate} is not within {self.geom}')
            # imaginary cell, that is within the grid
            return Cell(coordinate, Orientation.POINT_UP, [], self.geom, real=False)

        return cell

    def __iter__(self):
        return (cell.coordinate for cell in self.cells)

    def __len__(self) -> int:
        return len(self.cells)

    def __repr__(self):
        return f'<{Grid.__name__} {self.row_count=} {self.model=}>'
