from ..color import RGB
from ..grid.cell import Coordinate
from .HelperFunctions import gradient_wheel


#
# Fader class and its collection: the Faders class
#
class Faders:
    def __init__(self, grid):
        self.grid = grid
        self.fader_array: list[Fader] = []
        self.max_faders = 1000

    def add_fader(self, color, pos, change=0.1, intense=1.0, growing=False):
        new_fader = Fader(self.grid, color, pos, change, intense, growing)
        self.add_fader_obj(new_fader)

    def add_fader_obj(self, new_fader):
        if self.num_faders() < self.max_faders:
            self.fader_array.append(new_fader)

    def cycle_faders(self, refresh=True):
        if refresh:
            self.grid.clear()

        # Draw, update, and kill all the faders
        for f in self.fader_array:
            if f.is_alive():
                f.draw_fader()
                f.fade_fader()
            else:
                f.black_cell()
                self.fader_array.remove(f)

    def num_faders(self):
        return len(self.fader_array)


class Fader:
    def __init__(self, grid, color, pos, change=0.25, intense=1.0, growing=False):
        self.grid = grid
        self.pos = pos
        self.color = color
        self.intense = intense
        self.growing = growing
        self.decrease = change

    def draw_fader(self):
        gw = gradient_wheel(self.color, self.intense)
        self.grid.set(Coordinate(*self.pos), RGB(*gw))

    def fade_fader(self):
        if self.growing:
            self.intense += self.decrease
            if self.intense >= 1.0:
                self.intense = 1.0
                self.growing = False
                self.intense -= self.decrease
        else:
            self.intense -= self.decrease

    def is_alive(self):
        return self.growing or self.intense > 0.01

    def black_cell(self):
        self.grid.set(Coordinate(*self.pos), RGB(0, 0, 0))
