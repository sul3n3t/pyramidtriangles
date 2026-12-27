from pyramidtriangles.grid import Address, Coordinate, Face, Geometry, Position, Universe
from pyramidtriangles.grid.face import Panel
from pyramidtriangles.model.null import NullModel


def test_position_symmetry():
    for curr_id in range(256):
        assert Position.from_id(curr_id).id == curr_id


def test_coordinate_symmetry():
    geom = Geometry(origin=Coordinate(0, 0), rows=3)
    values = (
        ((0, 0), (2, 2)),
        ((1, 0), (1, 1)),
        ((1, 1), (2, 1)),
        ((1, 2), (3, 1)),
        ((2, 0), (0, 0)),
        ((2, 1), (1, 0)),
        ((2, 2), (2, 0)),
        ((2, 3), (3, 0)),
        ((2, 4), (4, 0)),
    )

    for (row, col), (x, y) in values:
        pos = Position(row, col)
        coord = Coordinate(x, y)
        assert Coordinate.from_pos(pos, geom) == coord
        assert coord.pos(geom) == pos


def test_cell_attributes():
    geom = Geometry(origin=Coordinate(0, 0), rows=3)
    triangle = Face(NullModel(), geom, [Panel(geom.origin, geom.rows, Address(Universe(1, 1), 4))])

    assert len(triangle.cells) == 9

    top = triangle[Position(0, 0)]
    assert top.is_top_corner
    assert top.is_left_edge
    assert top.is_right_edge
    assert top.is_up
    assert top.is_edge
    assert not top.is_bottom_edge

    left_corner = triangle[Position(2, 0)]
    assert left_corner.is_left_corner
    assert left_corner.is_left_edge
    assert left_corner.is_bottom_edge
    assert left_corner.is_up
    assert not left_corner.is_right_edge

    right_corner = triangle[Position(2, 4)]
    assert right_corner.is_right_corner
    assert right_corner.is_right_edge
    assert right_corner.is_bottom_edge
    assert right_corner.is_up
    assert not right_corner.is_left_edge

    inner = triangle[Position(1, 1)]
    assert inner.is_down
    assert not inner.is_left_edge
    assert not inner.is_right_edge
    assert not inner.is_bottom_edge
    assert not inner.is_edge
