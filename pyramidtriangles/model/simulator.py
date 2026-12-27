"""
Model to communicate with a Processing simulator over a TCP socket.
"""

import queue
import socket
from collections.abc import Iterable
from logging import getLogger

from ..grid import Cell
from . import DisplayColor, Run

SIM_DEFAULT = (188, 210, 229)  # BCD2E5, "off" color for simulator
logger = getLogger(__name__)


class SimulatorModel:
    def __init__(self, hostname: str, port: int):
        self.hostname = hostname
        self.port = port
        self.brightness = 1.0

        self.sock = None
        try:
            self.sock = socket.create_connection((self.hostname, self.port), 2.0)  # 2 second timeout
        except ConnectionError as e:
            e.filename = f'{self.hostname}:{self.port}'
            raise

        # queue of 'dirty' messages to send: "id r,g,b"
        self.message_queue = queue.SimpleQueue()

    def __repr__(self):
        return f'{SimulatorModel.__name__} ({self.hostname=}, {self.port=})'

    def set(self, cell: Cell, addr, color: DisplayColor):
        self._send_color([cell], color)

    def fill(self, runs: Iterable[Run], color: DisplayColor):
        # The simulator draws whole cells, so one message is enough for all the pixels of a run.
        self._send_color((run.cell for run in runs), color)

    def _send_color(self, cells: Iterable[Cell], color: DisplayColor):
        """Enqueues a message for each cell. They are sent by `go`."""
        rgb = ','.join(map(str, color.scale(self.brightness).rgb256))
        for cell in cells:
            self.message_queue.put(f'{cell.id} {rgb}\n')

    def go(self):
        while not self.message_queue.empty() and self.sock is not None:
            msg = self.message_queue.get()
            logger.debug(msg)
            self.sock.sendall(msg.encode())

    def activate(self, cells: Iterable[Cell]):
        """No activation needed for simulator."""

    def stop(self):
        # may be called more than once, or when the connection failed
        if self.sock is not None:
            self.sock.close()
            self.sock = None

    def __del__(self):
        """Model will stop if it is garbage collected."""
        self.stop()
