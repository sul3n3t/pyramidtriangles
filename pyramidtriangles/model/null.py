from collections.abc import Iterable

from . import DisplayColor, Run
lazy from ..grid import Address, Cell  # lazy, because grid imports this package


class NullModel:
    """
    Model that does nothing.

    Useful for initializing a Show that does nothing, developing a web UI, and tests.
    """

    brightness: float = 1.0

    def __repr__(self):
        return type(self).__name__

    def set(self, cell: Cell, addr: Address, color: DisplayColor) -> None: ...

    def fill(self, runs: Iterable[Run], color: DisplayColor) -> None: ...

    def go(self) -> None: ...

    def activate(self, cells: Iterable[Cell]) -> None: ...

    def stop(self) -> None: ...
