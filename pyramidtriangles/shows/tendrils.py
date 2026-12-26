import random
from logging import getLogger

from ..grid import Direction, Grid, Position, Pyramid, traversal
from ..util import choose_random_hsv
from . import Show

logger = getLogger(__name__)


class Tendrils(Show):
    grid: Grid

    def __init__(self, pyramid: Pyramid, frame_delay: float = 1.0):
        self.grid = pyramid.face
        self.frame_delay = frame_delay

    def set_pix(self, xyhsv, col, pix_arr):
        try:
            pixel = pix_arr[xyhsv[0]][xyhsv[1]]
            if pixel is not None:  # there isn't a pixel at every spot in the triangle
                logger.debug('row %s, column %s, step %s: %s', xyhsv[0], xyhsv[1], col, pixel)
                pixel(xyhsv[2])

        except Exception as e:
            logger.exception(e)

        xyhsv[0] = xyhsv[0] + 1
        xyhsv[1] = xyhsv[1]
        xyhsv[2] = xyhsv[2]
        return xyhsv

    def next_frame(self):
        n_rows = self.grid.row_count

        pix_rows = 21  # n_rows *  2 -1
        pix_arr = [[None for i in range(88)] for j in range(pix_rows)]

        a_ctr = 0
        for points in traversal.left_to_right(self.grid.geom):
            for row, col in points:
                cell = self.grid.select(Position(row=row, col=col))
                cell_pixels = self.grid.pixels(Position(row=row, col=col), Direction.LEFT_TO_RIGHT)
                y_coord = 19 - (row * 2) + 1
                if cell[0].is_down:
                    y_coord += 1
                for b_ctr, pixel in enumerate(cell_pixels):
                    try:
                        pix_arr[y_coord][a_ctr + b_ctr] = pixel
                    except IndexError:
                        logger.debug('FAILING MAP')
            a_ctr += 4

        self.grid.clear()

        while True:
            (x1, x2, x3, x4) = (
                random.randint(0, 87),
                random.randint(0, 87),
                random.randint(0, 87),
                random.randint(0, 87),
            )
            (hsv1, hsv2, hsv3, hsv4) = (
                choose_random_hsv(),
                choose_random_hsv(),
                choose_random_hsv(),
                choose_random_hsv(),
            )

            (y1, y2, y3, y4) = (0, 0, 0, 0)
            s1 = [y1, x1, hsv1]
            s2 = [y2, x2, hsv2]
            s3 = [y3, x3, hsv3]
            s4 = [y4, x4, hsv4]

            for ccol in range(n_rows * 2 - 1):
                logger.debug(ccol)
                s1 = self.set_pix(s1, ccol, pix_arr)
                s2 = self.set_pix(s2, ccol, pix_arr)
                s3 = self.set_pix(s3, ccol, pix_arr)
                s4 = self.set_pix(s4, ccol, pix_arr)
                self.grid.go()
                yield 0.5
            s1[2] = self.inc_hsv_s(s1[2])
            s2[2] = self.inc_hsv_s(s2[2])
            s3[2] = self.inc_hsv_s(s3[2])
            s4[2] = self.inc_hsv_s(s4[2])

            yield self.frame_delay

    def inc_hsv_s(self, hsv):
        hsv.s += 0.04
        if hsv.s >= 1.0:
            hsv.s = 0
        return hsv
