"""
What a grid draws on. The `pyramidtriangles.model` package has the models themselves, such as the one for sACN.
"""

from collections.abc import Iterable
from typing import NamedTuple, Protocol, runtime_checkable

from ..color import DisplayColor
from .cell import Cell
from .geom import CHANNELS_PER_PIXEL, Address


class Run(NamedTuple):
    """
    Pixels of one cell that are next to each other in one DMX universe.
    """

    cell: Cell
    address: Address  # of the first pixel
    length: int  # in pixels

    @property
    def end(self) -> Address:
        """The address right after the last pixel, which may be past the end of the universe."""
        return self.address._replace(offset=self.address.offset + self.length * CHANNELS_PER_PIXEL)


@runtime_checkable
class Model(Protocol):
    """
    Duck type for any kind of model. Basically a type interface.

    Any model type should implement these methods, which the ShowRunner uses.
    """

    brightness: float

    def activate(self, cells: Iterable[Cell]) -> None:
        """Called after Pyramid initialization."""
        ...

    def stop(self) -> None:
        """Stop model and cleanup resources."""
        ...

    def set(self, cell: Cell, addr: Address, color: DisplayColor) -> None:
        """
        Set one pixel to a particular color.

        sACN uses the address. The simulator uses the cell.
        """
        ...

    def fill(self, runs: Iterable[Run], color: DisplayColor) -> None:
        """
        Set many pixels to one color. This is much faster than setting them one by one.
        """
        ...

    def go(self) -> None:
        """Flush all buffered data out to devices."""
        ...
