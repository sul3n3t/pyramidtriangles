"""
The grid package contains all the classes for navigating, selecting, and setting colors for aspects
of the triangles.

# Terminology

## Classes to set/get color on triangle panels

* Grid is an abstract mapping of Location to Cell(s). Grids are also used to lookup or set colors for
cells. These methods are available on other Grid types.

* Panel describes where one large triangle light fixture, with 11 rows, is on a face and how it is wired. It is not a
Grid. To draw on a panel, use `pyramid.panel`.

* Face is a type of Grid for one side of the pyramid. It contains multiple panels with significant
dead space between them.

* Pyramid represents the whole pyramid with multiple sides. Each panel is accessible, though
typically shows will address one face or one panel as their canvas. Every show can access the Pyramid.

    * `pyramid.panel` is a Grid of one panel. The picture repeats on every panel.
    * `pyramid.face` is a Grid of one large face. The picture spans its panels, and is mirrored to the other large face.
    * `pyramid.faces` are the actual faces, each a Grid of its own, with nothing copied.

`go_tri.py` runs a pyramid of one panel for now. There, a panel and a face are the same, so check a new show on the full
pyramid too. The tests do that with `Pyramid.build`.

## Triangle cells

* Cell is a class referring to a "cell" (mini-triangle) within one of the panels. Cells are used to
navigate to other cells. To get/set the color of a Cell, use a type of Grid to `grid.get(cell)` or
`grid.set(cell, color)`.

* Pixel is an addressable pixel within a cell. Because cells are physically diffused together, it
is less useful to access individual pixels, though still available.

## Locations

* Coordinate is an (x, y) coordinate, where the left-bottom triangle is (0, 0). Create a
coordinate for (2, 3) with `Coordinate(2, 3)`.

* Position is a (row, column) position, where the top row is 0, and every row begins with column 0.
Create the apex position with `Position(0, 0)`.

* Cell ID is an integer to identify a single cell. It is only used by the simulator.

# Basic usage

Every Show has access to the Pyramid. Suppose the show will use one panel as a canvas and mirror
that data to all other panels.

```
class ExampleShow(Show):
    def __init__(self, pyramid):
        self.grid = pyramid.panel
```

The show can clear or initialize the grid (a replicated panel in this case).

```
self.grid.clear()               # sets all cells to black
self.grid.clear(HSV(.5,.5,.5))  # sets all cells to a color
```

Then the show can color all cells in a vertical line, from the triangle's apex down.

```
apex = self.grid.geom.apex
self.grid.set([cell for cell in self.grid.cells if cell.x == apex.x], HSV(.6,.6,.6))
```

# Selects

The select module contains various functional tools to selecting cells. Each function returns a
list of cells when called with a grid. These call be used with a grid similar to how a Coordinate
is used.

For example, `select.every` is the simplest select. It returns every Cell in a grid. It can be
used to set every Cell a color with the following.

```
self.grid.set(select.every, HSV(.4,.4,.4))
```

Similarly, to set all bottom edge Cells the same color, use:

```
self.grid.set(select.bottom_edge, HSV(.4,.4,.4))
```

There are select function for finding the neighboring Cells to a Location, triangular inset cells,
and hexagonal neighbor cells to a base location.

Please add more select functions if you find any you use repeatedly.

# Traversals

Traversals are functional tools, similar to selects. The difference with traversals is they return
a sequence of locations.
"""

from .cell import Cell, Direction, Orientation
from .face import Face
from .geom import Address, Coordinate, Geometry, Position, Universe
from .grid import Grid, Location, Pixel, Query, Selector
from .pyramid import Pyramid
from .select import (
    bottom_edge,
    edge_neighbors,
    every,
    hexagon,
    inset,
    left_edge,
    on_edge,
    pointed,
    pointed_down,
    pointed_up,
    right_edge,
    vertex_neighbors,
)
from .traversal import left_to_right, right_to_left, sweep
