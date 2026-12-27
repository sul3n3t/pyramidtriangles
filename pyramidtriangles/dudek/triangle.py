from ..grid import Coordinate
from .HelperFunctions import distance

NUM_BIG_TRI = 6

# Where the big triangles are, in steps of TRI_GEN cells. They are those of an earlier sculpture, and most of them are
# off the current panel.
BIG_COORD = [(0, 0), (1, 1), (2, 0), (4, 0), (5, 1), (6, 0)]

TRI_GEN = 12  # Size of Big Triangles - Fixed at 12


##
## tri cell primitives
##
def point_up(coord):
    (x, y) = coord
    return (x + y) % 2 == 0


def get_big_coord(strip):
    return BIG_COORD[strip]


def min_max_row():
    """Return the (minimum, maximum) row (y) values"""
    big_ys = [big_y for (big_x, big_y) in BIG_COORD]
    min_y, max_y = min(big_ys), max(big_ys)

    return min_y * TRI_GEN, (max_y * TRI_GEN) + (TRI_GEN - 1)


def min_max_column():
    """Return the (minimum, maximum) column (x) values"""
    big_xs = [big_x for (big_x, big_y) in BIG_COORD]
    min_x, max_x = min(big_xs), max(big_xs)

    return min_x * TRI_GEN, (max_x + 2) * TRI_GEN


def get_base(strip) -> Coordinate:
    (big_x, big_y) = get_big_coord(strip)
    return Coordinate(big_x * TRI_GEN, big_y * TRI_GEN)


def get_all_func(get_func):
    """
    Iterator over all Triangles
    Function must return a list of coordinates
    """
    return [coord for tri in range(NUM_BIG_TRI) for coord in get_func(tri)]


def center(strip=0) -> Coordinate:
    """Return a Triangle's center coordinate. Handles point-down triangles too"""
    coeff = 0.4 if point_up(get_big_coord(strip)) else 0.6
    return get_base(strip).adjust(x=TRI_GEN - 1, y=int(coeff * TRI_GEN))


def all_centers():
    return [center(strip) for strip in range(NUM_BIG_TRI)]


def corners(strip=0) -> list[Coordinate]:
    """Return the 3 corner coordinates of a Triangle"""
    pad = TRI_GEN - 1
    base = get_base(strip)
    if point_up(get_big_coord(strip)):
        return [base, base.adjust(pad, pad), base.adjust(pad + pad, 0)]  # L,C,R
    return [base.adjust(0, pad), base.adjust(pad, 0), base.adjust(pad + pad, pad)]  # L,C,R


def all_corners():
    """Return the corners of all triangles"""
    return get_all_func(corners)


def left_corner(strip=0):
    return corners(strip)[0]


def center_corner(strip=0):
    return corners(strip)[1]


def all_left_corners():
    return [left_corner(strip) for strip in range(NUM_BIG_TRI)]


def all_center_corners():
    return [center_corner(strip) for strip in range(NUM_BIG_TRI)]


def neighbors(coord: Coordinate) -> list[Coordinate]:
    """Return a list of the three tris neighboring a given coordinate"""
    (x, y) = coord

    if (x + y) % 2 == 0:  # Even
        _neighbors = [(1, 0), (0, -1), (-1, 0)]  # Point up
    else:
        _neighbors = [(1, 0), (0, 1), (-1, 0)]  # Point down

    return [coord.adjust(dx, dy) for (dx, dy) in _neighbors]


def tri_in_line(coord: Coordinate, direction: int, distance: int = 0) -> list[Coordinate]:
    """
    Return the coord and all pixels in the direction
    along the distance
    """
    cells = [coord]
    for _ in range(distance):
        coord = tri_nextdoor(coord, direction)
        cells.append(coord)
    return cells


def tri_in_direction(coord: Coordinate, direction: int, distance: int = 1) -> Coordinate:
    r"""
    Return the coordinates of the tri in a direction from a given tri.
    Direction is indicated by an integer
    There are 6 directions along hexagonal axes

     2  /\  1
     3 |  | 0
     4  \/  5

    """
    for _ in range(distance):
        coord = tri_nextdoor(coord, direction)
    return coord


def tri_nextdoor(coord: Coordinate, direction: int) -> Coordinate:
    """
    Return the coordinates of the adjacent tri in the given direction
    Even (point up) and odd (point down) tri behave different
    Coordinates determined from a lookup table
    """
    _evens = [(1, 0), (1, 0), (-1, 0), (-1, 0), (0, -1), (0, -1)]
    _odds = [(1, 0), (0, 1), (0, 1), (-1, 0), (-1, 0), (1, 0)]

    (x, y) = coord

    if (x + y) % 2 == 0:  # Even
        (dx, dy) = _evens[direction % 6]
    else:
        (dx, dy) = _odds[direction % 6]

    return coord.adjust(dx, dy)


def near_neighbor(coord: Coordinate, center_coord: Coordinate) -> Coordinate:
    """Return the neighbor of coord that is closest to center"""
    return sorted(neighbors(coord), key=lambda cell: distance(cell, center_coord))[0]


def get_ring(center_coord: Coordinate, size: int) -> list[Coordinate]:
    """Return a list of coordinates that make up a centered ring"""
    size = 1 + (2 * size)  # For hex shape

    t = tri_in_direction(center_coord, 4, size)
    results = []
    for i in range(6):
        for _ in range(size):
            results.append(t)
            t = tri_nextdoor(t, i)
    return results


def tri_shape(start: Coordinate, size: int) -> list[Coordinate]:
    """
    Return a list of coordinates that make up a triangle
    Triangle's left corner will be the 'start' pixel
    start's location will determine whether triangle points up or down
    Update: rewritten so cells go around in a loop
    """
    size = 2 * (size - 1)
    x = 1 if point_up(start) else 0

    return (
        tri_in_line(start, x, size)
        + tri_in_line(tri_in_direction(start, x, size), x + 4, size)
        + tri_in_line(tri_in_direction(start, x - 1, size), x + 2, size)
    )


def nested_triangles(start: Coordinate) -> list[list[Coordinate]]:
    """
    Return a list of lists of coordinates,
    A list of concentric triangles with the largest first
    with each triangle centered in the middle
    Triangle's left corner will be the 'start' pixel
    """
    left_corn = start
    direction = 1 if point_up(start) else 5

    cells = []
    for size in range(TRI_GEN, 0, -3):
        cells.append(tri_shape(left_corn, size))
        left_corn = tri_in_direction(tri_in_direction(left_corn, direction, 2), 0, 2)

    return cells


def inset_triangles(start: Coordinate, num_triangles: int = TRI_GEN) -> list[list[Coordinate]]:
    """
    Return a list of lists of coordinates,
    A list of inset triangles with the largest first
    with each triangle offset by 'direction'
    Triangle's left corner will be the 'start' pixel
    """
    left_corn = start

    cells = []
    for size in range(num_triangles, 0, -2):
        cells.append(tri_shape(left_corn, size))
        left_corn = tri_in_direction(left_corn, 0, 2)

    return cells
