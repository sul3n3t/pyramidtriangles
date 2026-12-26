import pytest

from pyramidtriangles.color import RGB
from pyramidtriangles.grid import Coordinate, Position, edge_neighbors, hexagon, inset
from pyramidtriangles.grid.face import PIXELS_PER_CELL

RED = RGB(255, 0, 0)
RED_RGBW = (255, 0, 0, 0)

ROWS_PER_PANEL = 11
# Rows have 1, 3, 5... cells from the top down, which adds up to the square of the number of rows.
CELLS_PER_PANEL = ROWS_PER_PANEL**2

# The full pyramid has two large faces, and a back face with a single panel.
PANELS_PER_FACE = [3, 3, 1]
TOTAL_PANELS = sum(PANELS_PER_FACE)

# A large face is three panels tall, with nothing in the middle. So its top panel starts two panels up, and is
# indented by one cell for each row below it.
TOP_PANEL_LEFT_CORNER = Coordinate(2 * ROWS_PER_PANEL, 2 * ROWS_PER_PANEL)
# The bottom row of a panel has 2 * ROWS_PER_PANEL - 1 cells, so its last cell is this far from its first.
TOP_PANEL_RIGHT_CORNER = TOP_PANEL_LEFT_CORNER.adjust(x=2 * ROWS_PER_PANEL - 2)

CELLS_IN_HEXAGON = 6


def test_single_pyramid_shape(pyramid):
    assert len(pyramid.faces) == 1
    assert len(pyramid.cells) == len(pyramid.panel) == CELLS_PER_PANEL


def test_full_pyramid_shape(full_pyramid):
    assert [len(face.panels) for face in full_pyramid.faces] == PANELS_PER_FACE
    assert len(full_pyramid.cells) == TOTAL_PANELS * CELLS_PER_PANEL
    assert len(full_pyramid.panel) == CELLS_PER_PANEL


def test_addresses_are_unique(full_pyramid):
    addresses = [addr for cell in full_pyramid.cells for addr in cell.addresses]
    assert len(addresses) == len(set(addresses)) == TOTAL_PANELS * CELLS_PER_PANEL * PIXELS_PER_CELL


def test_panel_is_replicated_to_every_panel(full_pyramid):
    full_pyramid.panel.set(Coordinate(0, 0), RED)

    model = full_pyramid.panel.model
    for face in full_pyramid.faces:
        for panel in face.panels:
            cell = face[panel.geom.origin]
            assert {model.at(addr) for addr in cell.addresses} == {RED_RGBW}
    # one cell is lit on each panel, and each of its pixels uses only the red channel
    assert sum(model.lit_by_universe().values()) == TOTAL_PANELS * PIXELS_PER_CELL


@pytest.mark.xfail(strict=True, reason='Face.build() puts the bottom right panel beyond the right edge of the face')
def test_full_face_panels_fit_within_face(full_pyramid):
    face = full_pyramid.faces[0]
    assert all(cell.coordinate in face.geom for cell in face.cells)


def test_face_is_mirrored_to_second_face(full_pyramid):
    # Uses the bottom left corner of the top panel. The bottom panels aren't mirrored properly, see above.
    full_pyramid.face.set(TOP_PANEL_LEFT_CORNER, RED)

    model = full_pyramid.face.model
    left, right, _ = full_pyramid.faces
    assert {model.at(addr) for addr in left[TOP_PANEL_LEFT_CORNER].addresses} == {RED_RGBW}
    assert {model.at(addr) for addr in right[TOP_PANEL_RIGHT_CORNER].addresses} == {RED_RGBW}
    # one cell is lit on each of the two faces, and each of its pixels uses only the red channel
    assert sum(model.lit_by_universe().values()) == 2 * PIXELS_PER_CELL


def test_clear(pyramid):
    pyramid.clear(RED)
    assert pyramid.face.model.lit_by_universe()
    pyramid.clear()
    assert not pyramid.face.model.lit_by_universe()


def test_only_clearing_the_pyramid_sends(full_pyramid):
    model = full_pyramid.face.model
    for grid in (full_pyramid.panel, full_pyramid.face, full_pyramid.faces[0]):
        grid.clear()
    assert model.frames == 0

    full_pyramid.clear()
    assert model.frames == 1


@pytest.mark.parametrize(('value', 'expected'), [(-1.0, 0.0), (0.5, 0.5), (2.0, 1.0)])
def test_brightness_is_clamped(pyramid, value, expected):
    pyramid.brightness = value
    assert pyramid.brightness == expected


def test_hexagon_in_the_middle(pyramid):
    # far enough from every edge of the panel for the whole hexagon to fit
    middle = Position(row=6, col=6)
    cells = list(pyramid.face.select(hexagon(middle)))
    assert len(set(cells)) == CELLS_IN_HEXAGON
    # each cell shares an edge with the next, all the way around
    for cell, following in zip(cells, cells[1:] + cells[:1], strict=True):
        assert following in pyramid.face.select(edge_neighbors(cell.position))


def test_hexagon_works_from_every_cell(pyramid, full_pyramid):
    """Hexagons which run off the grid are cut short."""
    for grid in (pyramid.face, full_pyramid.face):
        for cell in grid.cells:
            cells = list(grid.select(hexagon(cell.position)))
            assert cells[0] == cell
            assert len(cells) <= CELLS_IN_HEXAGON


def test_insets_cover_each_cell_once(pyramid):
    # there are fewer rings than rows, and the insets beyond the last ring are empty
    rings = [list(pyramid.face.select(inset(distance))) for distance in range(ROWS_PER_PANEL)]
    cells = [cell for ring in rings for cell in ring]
    assert len(cells) == len(set(cells)) == len(pyramid.face)
