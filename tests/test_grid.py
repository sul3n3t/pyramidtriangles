import pytest
from pytest import raises

from pyramidtriangles.color import HSV
from pyramidtriangles.grid import (
    Address,
    Coordinate,
    Face,
    Geometry,
    Position,
    Universe,
    bottom_edge,
    edge_neighbors,
    inset,
    left_edge,
    right_edge,
    vertex_neighbors,
)
from pyramidtriangles.grid.face import Panel
from pyramidtriangles.model.null import NullModel


def single_panel_grid(rows):
    geom = Geometry(origin=Coordinate(0, 0), rows=rows)
    return Face(NullModel(), geom, [Panel(geom.origin, geom.rows, Address(Universe(1, 1), 4))])


def test_triangle_counts():
    for row_count in range(1, 15):
        triangle = single_panel_grid(row_count)
        assert triangle.row_count == row_count

        expected_cell_count = Geometry.triangular_number(row_count)
        assert len(triangle) == len(triangle.cells) == expected_cell_count, (
            f'cell count {len(triangle.cells)} != expected {expected_cell_count} with rows {row_count}'
        )

        # Each edge has the same number of elements are the number or total rows.
        assert row_count == len(bottom_edge(triangle)) == len(left_edge(triangle)) == len(right_edge(triangle))


def test_cells_out_of_bounds():
    triangle = single_panel_grid(2)

    with raises(KeyError):
        triangle[Coordinate(-1, 0)]
    with raises(KeyError):
        triangle[Coordinate(0, -1)]
    with raises(KeyError):
        triangle[Position(0, 1)]  # Only (0, 0) in first row.
    with raises(KeyError):
        triangle[Position(1, 3)]
    with raises(KeyError):
        triangle[Position(2, 0)]  # Row 2 does not exist.

    with raises(TypeError):
        triangle[1]


def test_contains_only_the_triangle():
    rows = 3
    origin = Coordinate(4, 2)
    inside = {Coordinate(origin.x + x, origin.y + y) for y in range(rows) for x in range(y, 2 * rows - 1 - y)}
    geom = Geometry(origin, rows)
    nearby = {Coordinate(x, y) for x in range(-1, 12) for y in range(-1, 8)}
    assert {coordinate for coordinate in nearby if coordinate in geom} == inside

    triangle = single_panel_grid(rows)
    assert {coordinate for coordinate in nearby if coordinate in triangle} == set(triangle)
    assert Position(0, 0) in triangle
    assert Position(0, 1) not in triangle


@pytest.mark.parametrize('selector', ['every', None, 1.5])
def test_select_rejects_an_invalid_selector(selector):
    with raises(TypeError, match='invalid Cell selector'):
        single_panel_grid(2).select(selector)


def test_changing_an_inset_does_not_change_the_next():
    triangle = single_panel_grid(5)
    ring = triangle.select(inset(0))
    expected = list(ring)
    ring.clear()
    assert triangle.select(inset(0)) == expected


def test_cell_neighbors():
    triangle = single_panel_grid(5)

    # Upward facing cell
    (left, middle, right) = triangle.select(edge_neighbors(Coordinate(4, 2)))
    assert left.coordinate == Coordinate(3, 2)
    assert middle.coordinate == Coordinate(4, 1)
    assert right.coordinate == Coordinate(5, 2)

    (left, middle, right) = triangle.select(vertex_neighbors(Coordinate(4, 2)))
    assert left.coordinate == Coordinate(2, 1)
    assert middle.coordinate == Coordinate(4, 3)
    assert right.coordinate == Coordinate(6, 1)

    # Downward facing cell
    (left, middle, right) = triangle.select(edge_neighbors(Coordinate(3, 2)))
    assert left.coordinate == Coordinate(2, 2)
    assert middle.coordinate == Coordinate(3, 3)
    assert right.coordinate == Coordinate(4, 2)

    (left, middle, right) = triangle.select(vertex_neighbors(Coordinate(3, 2)))
    assert left is None  # left neighbor is off the panel and the whole face geometry
    assert middle.coordinate == Coordinate(3, 1)
    assert right.coordinate == Coordinate(5, 3)

    # Invalid cell
    assert not any(triangle.select(edge_neighbors(Position(1, -1))))
    assert not any(triangle.select(vertex_neighbors(Position(1, -1))))
    assert not any(triangle.select(edge_neighbors(Coordinate(2, 4))))
    assert not any(triangle.select(vertex_neighbors(Coordinate(2, 4))))


def test_build_face():
    single = Face.build(NullModel(), [[0]])
    assert len(single.panels) == 1
    assert single.geom.height == 11

    double = Face.build(NullModel(), [[], [0, 2]])
    assert len(double.panels) == 2
    assert double.geom.height == 2 * 11
    assert sorted(p.corner for p in double.panels) == [Coordinate(0, 0), Coordinate(22, 0)]
    assert sorted(p.start.universe.id for p in double.panels) == [1, 12]

    full = Face.build(NullModel(), [[0], [], [0, 4]])
    assert len(full.panels) == 3
    assert full.geom.height == 3 * 11
    assert sorted(p.corner for p in full.panels) == [Coordinate(0, 0), Coordinate(22, 22), Coordinate(44, 0)]
    assert sorted(p.start.universe.id for p in full.panels) == [1, 12, 23]


@pytest.mark.parametrize('rows_per_panel', [1, 2, 11])
def test_every_place_for_a_panel_fills_the_face_once(rows_per_panel):
    """Panels that point up and down fit together, without gaps or overlaps."""
    spec = [list(range(2 * row + 1)) for row in range(4)]
    face = Face.build(NullModel(), spec, rows_per_panel=rows_per_panel)
    cells = [cell for panel in face.panels for cell in panel.cells(face.geom)]
    assert len({cell.coordinate for cell in cells}) == len(cells) == face.geom.cell_count
    assert all(cell.coordinate in face.geom for cell in cells)
    for cell in cells:
        assert cell.is_up == (cell.col % 2 == 0)


@pytest.mark.parametrize('spec', [[[1]], [[-1]], [[], [3]]])
def test_build_face_rejects_a_panel_outside_the_face(spec):
    with raises(ValueError, match='does not fit in row'):
        Face.build(NullModel(), spec)


class CountingColor:
    """Counts how often its value is converted for output."""

    def __init__(self, color):
        self.color = color
        self.conversions = 0

    def scale(self, factor):
        self.color = self.color.scale(factor)
        return self

    @property
    def rgbw256(self):
        self.conversions += 1
        return self.color.rgbw256


def test_set_converts_color_once(full_pyramid):
    """Converting the color again for every pixel made shows several times slower."""
    color = CountingColor(HSV(0.5, 1.0, 1.0))
    grid = full_pyramid.panel
    grid.set(grid.cells, color)
    assert color.conversions == 1


def test_set_uses_current_color_and_brightness(pyramid):
    grid = pyramid.face
    cell = grid[Coordinate(0, 0)]
    color = HSV(0.5, 1.0, 1.0)
    for value, brightness in [(1.0, 1.0), (0.5, 1.0), (0.5, 0.5)]:
        color.v = value
        pyramid.brightness = brightness
        grid.set(cell, color)
        expected = HSV(0.5, 1.0, value * brightness).rgbw256
        assert {grid.model.at(addr) for addr in cell.addresses} == {expected}
