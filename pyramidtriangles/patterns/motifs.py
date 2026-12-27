"""
How classical triangular motifs divide the panel into pieces.

Each function tells which piece of a motif a cell belongs to. The shows named after the motifs draw with them, and
`shapes` turns them into shapes for designs. So changing one changes that show, and every design with that shape.
"""

from typing import NamedTuple

from .spots import Rows, Spot

# What `cut` returns for cells that no cut removes
FRAME = 0  # the cells around the edge
SOLID = 4  # the cells that are never cut out


def cut(rows: Rows, height: int) -> int:
    """
    Tells which cut removes a cell from the triangle inside a frame one cell wide.

    A cut takes the middle out of a triangle and leaves three of half the height, which are cut next. The triangle in
    the frame is 8 rows high, so there are three cuts: 4, 2 and 1 rows. Returns 1 to 3, or FRAME or SOLID.
    """
    if min(rows) == 0:
        return FRAME
    rows = Rows(*(n - 1 for n in rows))

    level = 1
    half = (height - 3) // 2  # the frame takes a row from each of the three sides
    while half:
        # A cell in one of the three corner triangles is at least half the height from the edge opposite.
        corner = next((edge for edge in range(3) if rows[edge] >= half), None)
        if corner is None:
            return level
        rows = rows.move(corner, -half)
        half //= 2
        level += 1
    return SOLID


SCALE_ROWS = 2


def on_scale(spot: Spot) -> bool:
    """Tells if a cell is on a scale, which is an upright triangle two rows high, or in a gap between scales."""
    # Rows left over after counting whole scales from each edge. The scales are moved by one row, to center them.
    left_over = sum((n - 1) % SCALE_ROWS for n in spot.rows)
    return left_over == (SCALE_ROWS - 1 if spot.is_up else SCALE_ROWS - 2)


SPACING = 3  # rows between the middles of neighboring triangles


def triangle(spot: Spot) -> Rows | None:
    """
    Finds the middle cell of the triangle that a cell belongs to, or None if it is between the triangles.

    Each triangle is a down-pointing cell and the three cells around it.
    """
    middles = [spot.rows.move(edge, -1) for edge in range(3)] if spot.is_up else [spot.rows]
    return next((middle for middle in middles if all(n % SPACING == 0 for n in middle)), None)


class Leaf(NamedTuple):
    star: Rows  # the middle of the star
    is_tip: bool


def leaf(spot: Spot) -> Leaf | None:
    """
    Finds the star that a cell belongs to, or None if it is between the stars.

    A star has 12 cells: six around the middle, and a tip on each of those.
    """

    def is_star(point: Rows) -> bool:
        return point.bottom % 3 == 1 and point.left % 3 == 2

    for point in spot.points:
        if is_star(point):
            return Leaf(point, is_tip=False)

    for edge in range(3):
        # A tip points away from the middle of its star, which is past the opposite side of the cell.
        if spot.is_up:
            middle = Rows(*(n + 1 for n in spot.rows)).move(edge, -2)
        else:
            middle = spot.rows.move(edge, 2)
        if is_star(middle):
            return Leaf(middle, is_tip=True)
    return None


class Place(NamedTuple):
    group: tuple[int, int]
    member: int  # 0 to 2, the place of the hexagon in its group


def place(hexagon: Rows) -> Place:
    """
    Puts a hexagon, given by its middle, in a group of three that touch each other.
    """
    # Count the hexagons in two directions from one near the middle of the panel. The directions are 60 degrees apart.
    bottom, left = hexagon.bottom - 3, hexagon.left - 4
    up = (left - bottom) // 3
    across = bottom + up

    # A group is a hexagon and its next neighbor in each direction.
    match (across - up) % 3:
        case 1:
            return Place((across - 1, up), 1)
        case 2:
            return Place((across, up - 1), 2)
        case _:
            return Place((across, up), 0)


def color_index(group: tuple[int, int]) -> int:
    """Picks one of three colors for a group, so that groups that touch have different ones."""
    across, _ = group  # enough, because going from a group to one it touches never changes this by a multiple of 3
    return across % 3


def sides(spot: Spot) -> tuple[int, int]:
    """
    Tells which side of a cube a cell is on, before and after the flip.

    A cube is a hexagon of six cells, and each of its three sides is two cells. Up cells stay on the same side. Down
    cells move to the side next to it, which turns the cube inside out.
    """
    middle = spot.hexagon
    offsets = [middle[edge] - spot.rows[edge] for edge in range(3)]
    if spot.is_up:
        side = offsets.index(1)
        return side, side
    edge = offsets.index(0)
    return (edge + 2) % 3, (edge + 1) % 3


def bird(spot: Spot) -> Rows:
    """
    Finds the middle cell of the bird that a cell belongs to.

    A bird is a pinwheel of seven cells: one in the middle, the three around it, and one more on the same side of each
    of those. Birds that point up and birds that point down fill the panel together, without gaps.
    """

    def is_middle(rows: Rows) -> bool:
        # The middles repeat every seven cells. These weights are what makes the pinwheels fit together.
        return (rows.bottom + 2 * rows.left + 4 * rows.right) % 7 == 0

    # Crossing a side of an up cell takes one row off, and crossing a side of a down cell adds one.
    step = 1 if spot.is_up else -1
    neighbors = [spot.rows.move(edge, -step) for edge in range(3)]
    arms = [neighbor.move((edge + 1) % 3, step) for edge, neighbor in enumerate(neighbors)]
    return next(rows for rows in (spot.rows, *neighbors, *arms) if is_middle(rows))


def beam(spot: Spot) -> int | None:
    """
    Tells which of the three beams a cell is on, or None for the hole in the middle.

    The triangle is two rings, each one cell wide. A beam is the outer ring along one side, then the inner ring along
    the next side. That is what makes the triangle impossible.
    """
    ring = min(spot.rows)
    if ring > 1:
        return None
    # A cell in a corner is on two sides of its ring. The outer ring gives it to one of them, and the inner ring to the
    # other, so that the two parts of each beam touch.
    neighbor = 1 if ring else 2
    side = next(n for n in range(3) if spot.rows[n] == ring and spot.rows[(n + neighbor) % 3] != ring)
    return (side - ring) % 3
