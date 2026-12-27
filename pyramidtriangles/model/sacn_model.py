"""
Model to communicate with Devices listening for sACN DMX data

Pixels are representations of the addressable unit in your object. Cells can have multiple pixels in this model only
have one LED each.
"""

from collections.abc import Iterable, Mapping
from logging import getLogger

import sacn

from . import DisplayColor, Run
lazy from ..grid import Address, Cell  # lazy, because grid imports this package

logger = getLogger(__name__)

# The most frames sent each second. DMX can't refresh a full universe more than about 44 times a second, and sACN
# sources are meant to stay within that.
DEFAULT_FPS = 44


class sACN:
    def __init__(self, bind_address: str, brightness: float = 1.0, fps: int = DEFAULT_FPS):
        self.brightness = brightness
        self.sender = sacn.sACNsender(
            bind_address=bind_address,
            universeDiscovery=False,
            fps=fps,
        )
        # dict of DMX universe to its DMX channels
        self.universes = {}

    def activate(self, cells: Iterable[Cell]):
        """Called after Pyramid initialization."""
        self.sender.start()

        # dictionary which will hold up to 512 bytes for each universe, universes are keys to the arrays.
        self.universes = allocate_universes(cells)
        for universe_index in sorted(self.universes):
            logger.debug(
                'Activating sACN universe %d (%d channels)', universe_index, len(self.universes[universe_index])
            )
            self.sender.activate_output(universe_index)
            self.sender[universe_index].multicast = True

    def stop(self):
        for universe_index in self.universes:
            self.sender.deactivate_output(universe_index)
        self.sender.stop()

    def __del__(self):
        """Model will stop if it is garbage collected."""
        self.stop()

    def set(self, cell, addr: Address, color: DisplayColor):
        color = color.scale(self.brightness)
        try:
            channels = self.universes[addr.universe.id]
        except KeyError:
            raise IndexError(f'attempt to set channel in undefined universe {addr.universe.id}') from None

        # our Color tuples have their channels in the same order as sACN
        for i, c in enumerate(color.rgbw256):
            if not 0 <= c < 256:
                raise ValueError(f'bad RGBW value {c}')
            try:
                channels[addr.offset + i] = c
            except IndexError:
                raise IndexError(
                    f'internal error in sACN model; failed to assign to universe {addr.universe.id}, '
                    f'address {addr.offset}'
                ) from None

    def fill(self, runs: Iterable[Run], color: DisplayColor):
        rgbw = bytes(color.scale(self.brightness).rgbw256)
        for _, address, length in runs:
            channels = self.universes.get(address.universe.id)
            if channels is None:
                raise IndexError(f'attempt to set channels in undefined universe {address.universe.id}')
            data = rgbw * length
            end = address.offset + len(data)
            if end > len(channels):  # assigning past the end would make the universe longer
                raise IndexError(f'attempt to set channels past the end of universe {address.universe.id}')
            channels[address.offset : end] = data

    def go(self):
        """
        Sends out DMX data for each universe.

        This could be optimized to just send data that has changed.
        """
        for universe_id, channels in self.universes.items():
            self.sender[universe_id].dmx_data = channels


def allocate_universes(cells: Iterable[Cell]) -> Mapping[int, bytearray]:
    """
    Returns a dict from DMX universe_id -> its channels, all zero
    """
    universes = set()
    for cell in cells:
        universes |= cell.universes
    return {u.id: bytearray(u.size) for u in universes}
