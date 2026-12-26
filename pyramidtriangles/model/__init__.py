"""
This package contains models which connect
"""

from collections.abc import Iterable
from typing import NamedTuple, Protocol, runtime_checkable

lazy from ..grid import Address, Cell  # lazy, because grid imports this package
lazy from ..grid.geom import CHANNELS_PER_PIXEL


@runtime_checkable
class DisplayColor(Protocol):
    """
    Duck type for displayable color. Basically a type interface.

    Any color type should implement these methods, which are used for display, configuration, and brightness scaling.
    """

    @property
    def rgb256(self) -> tuple[int, int, int]:
        """
        Emit an RGB triple in [0-255]. Used by the simulator model.
        """
        return 0, 0, 0

    @property
    def rgbw256(self) -> tuple[int, int, int, int]:
        """
        Emit an RGBW quadruple in [0-255].
        """
        return 0, 0, 0, 0

    @property
    def hsv(self) -> tuple[float, float, float]:
        """
        Returns an HSV representation. Used for HSV show knobs.
        """
        return 0.0, 0.0, 0.0

    def scale(self, factor: float) -> DisplayColor:
        """
        Scales the brightness by a factor in [0,1].
        """
        return self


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
