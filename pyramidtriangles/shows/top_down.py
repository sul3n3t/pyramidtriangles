from ..color import HSV
from . import Show


class TopDown(Show):
    """Simple Demo Show. Move from Top of Triangle To Bottom, lighting each row at a time"""

    def __init__(self, pyramid, frame_delay=1.0):
        self.grid = pyramid.face
        self.frame_delay = frame_delay

    def next_frame(self):
        self.grid.clear()
        # The top of a large face has no panels, and would leave the lights dark for a while.
        rows = sorted({cell.row for cell in self.grid.cells})
        decr = 1.0 / len(rows)

        hsv = HSV(1.0, 1, 1)

        for row in rows:
            self.grid.set((c for c in self.grid.cells if c.row == row), hsv)
            self.grid.go()

            hsv.h -= decr
            yield self.frame_delay
