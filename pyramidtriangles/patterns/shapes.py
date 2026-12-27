"""
Shapes that divide the panel into pieces.

A shape is a function that takes a cell and returns its Mark. Add one to SHAPES, and designs can use it.
"""

from collections import defaultdict
from collections.abc import Callable, Hashable
from math import atan2, hypot, tau
from typing import NamedTuple

from ..shows._motif import Spot
from ..shows.cosmati import cut
from ..shows.hemp_leaf import leaf
from ..shows.impossible_triangle import beam
from ..shows.nasrid_birds import bird
from ..shows.reversible_cubes import sides
from ..shows.scales import on_scale
from ..shows.tetractys import SPACING, triangle
from ..shows.tortoiseshell import color_index, place

PANEL_ROWS = 11
BACKGROUND = None  # the tone of a cell that isn't part of the shape


class Mark(NamedTuple):
    """What a shape says about one cell."""

    piece: Hashable  # cells with the same piece belong together
    tone: int | None  # which color of the palette to use, or BACKGROUND


class Part(NamedTuple):
    """A cell, its mark, and where it is in its piece."""

    spot: Spot
    tone: int | None
    # From the middle of the panel to the middle of the piece, where a cell is 1 wide. y points down.
    x: float
    y: float
    reach: float  # from the middle of the piece to the cell
    turn: float  # clockwise around the middle of the piece, from 0 to 1


type Shape = Callable[[Spot], Mark]


def triangles(spot: Spot) -> Mark:
    """Triangles three rows high, that point up and down."""
    size = 3
    # Moved by a row from two of the edges, because 11 rows don't divide by 3.
    moved = [spot.rows.bottom, spot.rows.left - 1, spot.rows.right - 1]
    points_up = sum(n % size for n in moved) == (size - 1 if spot.is_up else size - 2)
    return Mark((points_up, *(n // size for n in moved)), 0 if points_up else 1)


def scales(spot: Spot) -> Mark:
    """Upright triangles two rows high in three colors, and the gaps between them."""
    is_scale = on_scale(spot)
    bottom, left, right = ((n - 1) // 2 for n in spot.rows)
    return Mark((is_scale, bottom, left, right), (left - bottom) % 3 if is_scale else BACKGROUND)


def hexagons(spot: Spot) -> Mark:
    """Hexagons of six cells, in three colors."""
    middle = spot.hexagon
    return Mark(middle, middle.bottom % 3)


def cubes(spot: Spot) -> Mark:
    """Hexagons that look like cubes, because each has three sides of different colors."""
    side, _ = sides(spot)
    return Mark(spot.hexagon, side)


def diamonds(spot: Spot) -> Mark:
    """The sides of the cubes, as pieces of their own."""
    side, _ = sides(spot)
    return Mark((spot.hexagon, side), side)


def birds(spot: Spot) -> Mark:
    """Pinwheels of seven cells, that point up and down."""
    middle = bird(spot)
    return Mark(middle, 0 if sum(middle) == PANEL_ROWS - 1 else 1)


def stars(spot: Spot) -> Mark:
    """Six-pointed stars of twelve cells, with gaps between them."""
    found = leaf(spot)
    if found is None:
        return Mark(spot.hexagon, BACKGROUND)
    return Mark(found.star, 1 if found.is_tip else 0)


def clusters(spot: Spot) -> Mark:
    """Groups of three hexagons, in three colors."""
    group = place(spot.hexagon).group
    return Mark(group, color_index(group))


def ten_triangles(spot: Spot) -> Mark:
    """Ten triangles of four cells, in rows of 1, 2, 3 and 4."""
    middle = triangle(spot)
    if middle is None:
        return Mark(spot.rows, BACKGROUND)
    return Mark(middle, middle.bottom // SPACING)


def cut_triangles(spot: Spot) -> Mark:
    """A triangle with holes of three sizes, in a frame."""
    level = cut(spot.rows, PANEL_ROWS)
    corners = tuple((n - 1) // 4 for n in spot.rows)  # keeps holes in different corners apart
    return Mark((level, corners), level % 4)


def rings(spot: Spot) -> Mark:
    """Triangles inside each other, each one cell wide. Each has three pieces, so that light can go around it."""
    ring = min(spot.rows)
    return Mark((ring, sectors(spot).piece), ring % 3)


def beams(spot: Spot) -> Mark:
    """The impossible triangle, with a dark hole in the middle. Each cell is a piece, so that light can run along it."""
    return Mark(spot.rows, beam(spot))


def sectors(spot: Spot) -> Mark:
    """Three large kites that meet in the middle, one for each corner."""
    kite = max(range(3), key=lambda edge: (spot.rows[edge], spot.rows[edge - 1]))
    return Mark(kite, kite)


SHAPES: dict[str, Shape] = {
    shape.__name__: shape
    for shape in (
        triangles,
        scales,
        hexagons,
        cubes,
        diamonds,
        birds,
        stars,
        clusters,
        ten_triangles,
        cut_triangles,
        rings,
        beams,
        sectors,
    )
}


def divide(shape: Shape, spots: list[Spot]) -> list[Part]:
    """Divides the panel into the pieces of a shape."""
    marks = [(spot, shape(spot)) for spot in spots]
    pieces = defaultdict(list)
    for spot, mark in marks:
        pieces[mark.piece].append(spot)

    parts = []
    for spot, mark in marks:
        piece = pieces[mark.piece]
        x = sum(other.x for other in piece) / len(piece)
        y = sum(other.y for other in piece) / len(piece)
        reach = hypot(spot.x - x, spot.y - y)
        turn = atan2(spot.y - y, spot.x - x) / tau % 1 if reach else 0.0
        parts.append(Part(spot, mark.tone, x, y, reach, turn))
    return parts
