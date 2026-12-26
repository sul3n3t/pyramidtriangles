from ..color import HSV
from ..dudek.triangle import all_center_corners, all_left_corners, inset_triangles, tri_in_direction
from ..grid.cell import Coordinate
from ..util import choose_random_hsv
from . import Show


class MovingPyramids(Show, disable=True):
    def __init__(self, pyramid, frame_delay=0.5):
        self.tri = pyramid.face
        self.time = 0
        self.speed = frame_delay
        self.color = choose_random_hsv()

    def next_frame(self):
        while True:
            self.tri.clear()

            self.draw_inset_triangles()

            self.time += 1

            # self.color = (self.color + 2) % maxColor
            self.color.h += 0.01
            yield self.speed

    def draw_inset_triangles(self):
        for left_corner in all_left_corners():
            x = self.get_offset(12, self.time * 2)
            corner = tri_in_direction(left_corner, 0, x)

            for triangle in inset_triangles(corner, 12 - x):
                for p in triangle:
                    color = HSV(0.2, 1, 1)
                    self.tri.set(Coordinate(*p), color)
                # self.tri.set(map(lambda pair: Coordinate(*pair), triangle), wheel(color))

        for center_corner in all_center_corners():
            x = self.get_offset(12, self.time * 2)
            corner = self.push_down_one(tri_in_direction(center_corner, 3, x - 2))

            for triangle in inset_triangles(corner, x):
                color = self.color
                color.s += 0.2
                self.tri.set((Coordinate(*pair) for pair in triangle), color)

    @staticmethod
    def push_down_one(coord):
        x, y = coord
        return x - 1, y

    @staticmethod
    def get_offset(width, time):
        x = time % (width * 2)
        if x > width:
            x = (width * 2) - x
        return x
