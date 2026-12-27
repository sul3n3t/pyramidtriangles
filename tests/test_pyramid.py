import pytest

from pyramidtriangles.color import RGB
from pyramidtriangles.grid import Coordinate, Position, edge_neighbors, hexagon, inset
from pyramidtriangles.grid.face import PIXELS_PER_CELL
from pyramidtriangles.grid.grid import BLACK

RED = RGB(255, 0, 0)
RED_RGBW = (255, 0, 0, 0)

ROWS_PER_PANEL = 11
# Rows have 1, 3, 5... cells from the top down, which adds up to the square of the number of rows.
CELLS_PER_PANEL = ROWS_PER_PANEL**2

# The full pyramid has two large faces, and a back face with a single panel.
PANELS_PER_FACE = [3, 3, 1]
TOTAL_PANELS = sum(PANELS_PER_FACE)

# The bottom row of a panel has the most cells.
PANEL_WIDTH = 2 * ROWS_PER_PANEL - 1
UNIVERSES_PER_PANEL = 11  # a universe only ever holds cells of one panel

# A large face is three panels tall, with nothing in the middle. So its top panel starts two panels up, and is
# indented by one cell for each row below it.
TOP_PANEL_LEFT_CORNER = Coordinate(2 * ROWS_PER_PANEL, 2 * ROWS_PER_PANEL)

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


def test_full_face_panels_sit_in_its_corners(full_pyramid):
    for face in full_pyramid.faces[:2]:
        assert all(cell.coordinate in face.geom for cell in face.cells)
        assert {panel.geom.origin for panel in face.panels} == {
            Coordinate(0, 0),
            Coordinate(face.geom.width - PANEL_WIDTH, 0),
            TOP_PANEL_LEFT_CORNER,
        }
        # the tips of the three panels are the tips of the face
        assert sum(cell.is_left_corner for cell in face.cells) == 1
        assert sum(cell.is_right_corner for cell in face.cells) == 1
        assert sum(cell.is_top_corner for cell in face.cells) == 1


def test_panels_take_universes_from_the_bottom_up(full_pyramid):
    """This is the order the panels have to be wired in. Moving a panel in the geometry must not change it."""
    starts = []
    for face in full_pyramid.faces:
        panels = sorted(face.panels, key=lambda panel: (panel.geom.origin.y, panel.geom.origin.x))
        starts.extend(panel.start.universe.id for panel in panels)
    assert starts == [1 + i * UNIVERSES_PER_PANEL for i in range(TOTAL_PANELS)]


def test_face_is_mirrored_to_second_face(full_pyramid):
    left, right, _ = full_pyramid.faces
    model = full_pyramid.face.model
    for cell in left.cells:
        full_pyramid.face.set(cell.coordinate, RED)

        mirrored = right[Coordinate(left.geom.width - 1 - cell.x, cell.y)]
        assert {model.at(addr) for addr in cell.addresses + mirrored.addresses} == {RED_RGBW}
        # one cell is lit on each of the two faces, and each of its pixels uses only the red channel
        assert sum(model.lit_by_universe().values()) == 2 * PIXELS_PER_CELL

        full_pyramid.face.set(cell.coordinate, BLACK)


def test_empty_space_on_a_face_keeps_the_pattern_of_cells(full_pyramid):
    """Each row alternates between cells that point up and down, whether or not a panel is there."""
    face = full_pyramid.faces[0]
    for row in range(face.row_count):
        for col in range(face.geom.row_length(row)):
            assert face[Position(row, col)].is_up == (col % 2 == 0)


def test_hexagon_over_empty_space_is_cut_short(full_pyramid):
    """A hexagon at the inner edge of a panel only lights the part of it that is on the panel."""
    face = full_pyramid.face
    corner = Coordinate(PANEL_WIDTH - 1, 0)  # the inner corner of the bottom left panel
    # clockwise from the corner: three cells of the hexagon are in the empty space, or past the panel's sloping edge
    left, above_left = corner.adjust(x=-1), corner.adjust(x=-1, y=1)
    lit = [cell.coordinate for cell in face.select(hexagon(corner)) if cell.real]
    assert lit == [corner, above_left, left]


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
