"""
Shared parts of the shows that draw a classical triangular motif.

The motifs and their sources are collected at https://claude.ai/artifact/6uyVcE6nCTTBR3gqCY4wt5

The name of this file starts with an underscore so that it isn't loaded as a show.
"""

from abc import abstractmethod
from collections.abc import Generator

from ..grid import Pyramid
from ..patterns.spots import spots
from . import Show, ValueKnob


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
