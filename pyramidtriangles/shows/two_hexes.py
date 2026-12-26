from ..color import HSV
from ..grid import Pyramid, hexagon
from ..grid.cell import Position
from . import Show


class TwoHexes(Show):
    def __init__(self, pyramid: Pyramid, frame_delay=0.1):
        self.grid = pyramid.panel
        self.frame_delay = frame_delay

        self.n_cells = len(self.grid.cells)
        # from IPython import embed; embed()

    def next_frame(self):
        row = 11  # noqa: F841 - kept for reference
        while True:
            hsv1 = HSV(1.0, 1, 1)
            hsv2 = HSV(0.5, 1, 1)
            self.grid.clear()

            h1_c = 0
            h2_c = self.grid.geom.row_length(10) - 1

            for _ in range(1, 12):
                self.grid.clear()
                h1 = hexagon(Position(row=10, col=h1_c))
                h2 = hexagon(Position(row=10, col=h2_c))
                self.grid.set(h1, hsv1)
                self.grid.set(h2, hsv2)
                self.grid.go()
                yield 5.0
                h1_c += 1  # noqa: SIM113 - mirrors h2_c
                h2_c -= 1

            yield self.frame_delay
