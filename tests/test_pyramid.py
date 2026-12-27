import pytest

from pyramidtriangles.color import RGB
from pyramidtriangles.grid import (
    Coordinate,
    Direction,
    Orientation,
    Position,
    bottom_edge,
    edge_neighbors,
    hexagon,
    inset,
    left_edge,
    on_edge,
    right_edge,
    vertex_neighbors,
)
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

# A large face has room for three rows of panels, with the top row empty. In the middle row, one panel points down
# between two empty places.
FACE_WIDTH = 2 * (3 * ROWS_PER_PANEL) - 1
MIDDLE = FACE_WIDTH // 2
DOWN_PANEL_TIP = Coordinate(MIDDLE, ROWS_PER_PANEL)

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
    """The same light, counted along the wiring, is lit on every panel. One that points down is upside down."""
    model = full_pyramid.panel.model
    panels = [(face, panel) for face in full_pyramid.faces for panel in face.panels]
    wiring = [[cell.addresses for cell in panel.cells(face.geom)] for face, panel in panels]

    first_panel = min(full_pyramid.faces[0].panels, key=lambda panel: panel.corner)
    for i, cell in enumerate(first_panel.cells(full_pyramid.faces[0].geom)):
        for direction in Direction:
            pixels = list(full_pyramid.panel.pixels(cell.coordinate, direction))
            expected = [addr for addresses in wiring for addr in addresses[i]]
            if not direction.natural_for(cell.orientation):
                expected = [addr for addresses in wiring for addr in reversed(addresses[i])]
            assert [pixel.address for pixel in pixels] == expected

    full_pyramid.panel.set(Coordinate(0, 0), RED)
    # one cell is lit on each panel, and each of its pixels uses only the red channel
    assert sum(model.lit_by_universe().values()) == TOTAL_PANELS * PIXELS_PER_CELL


@pytest.mark.parametrize('select', [on_edge, left_edge, right_edge, bottom_edge, *map(inset, range(ROWS_PER_PANEL))])
def test_panel_selectors_ignore_the_face_around_it(pyramid, full_pyramid, select):
    """They used to look for the edges of the whole face, where a panel is only one part."""
    expected = [cell.coordinate for cell in pyramid.panel.select(select)]
    assert [cell.coordinate for cell in full_pyramid.panel.select(select)] == expected


@pytest.mark.parametrize('near', [edge_neighbors, vertex_neighbors, hexagon])
def test_panel_neighbors_ignore_the_face_around_it(pyramid, full_pyramid, near):
    for cell in full_pyramid.panel.cells:
        for location in (cell.coordinate, cell.position):
            expected = [found and found.coordinate for found in near(location)(pyramid.panel)]
            assert [found and found.coordinate for found in near(location)(full_pyramid.panel)] == expected


def test_large_faces_match_the_real_frame(full_pyramid):
    """A panel in each bottom corner, and one that points down right above the middle of them."""
    for face in full_pyramid.faces[:2]:
        assert face.geom.width == FACE_WIDTH
        assert all(cell.coordinate in face.geom for cell in face.cells)
        assert {(panel.corner, panel.orientation) for panel in face.panels} == {
            (Coordinate(0, 0), Orientation.POINT_UP),
            (Coordinate(FACE_WIDTH - PANEL_WIDTH, 0), Orientation.POINT_UP),
            (DOWN_PANEL_TIP.adjust(x=ROWS_PER_PANEL - 1, y=ROWS_PER_PANEL - 1), Orientation.POINT_DOWN),
        }

        middle_row = [cell for cell in face.cells if cell.y >= ROWS_PER_PANEL]
        for height in range(ROWS_PER_PANEL):  # from the tip up, each row reaches one cell further to both sides
            columns = sorted(cell.x for cell in middle_row if cell.y == DOWN_PANEL_TIP.y + height)
            assert columns == list(range(MIDDLE - height, MIDDLE + height + 1))


def test_wiring_of_a_panel_that_points_down(full_pyramid):
    """It is a normal panel turned half way around, so its lights start at the top right."""
    face = full_pyramid.faces[0]
    (panel,) = (panel for panel in face.panels if panel.orientation is Orientation.POINT_DOWN)
    cells = panel.cells(face.geom)
    top = DOWN_PANEL_TIP.y + ROWS_PER_PANEL - 1

    assert cells[0].addresses[0] == panel.start
    assert cells[0].coordinate == Coordinate(MIDDLE + ROWS_PER_PANEL - 1, top)
    assert cells[-1].coordinate == DOWN_PANEL_TIP
    # the lights cross the top row to the left through the cells that point down, and come back through the others
    across, back = cells[:ROWS_PER_PANEL], cells[ROWS_PER_PANEL:PANEL_WIDTH]
    assert {cell.y for cell in across + back} == {top}
    assert all(cell.is_down for cell in across)
    assert all(cell.is_up for cell in back)
    assert [cell.x for cell in across] == sorted((cell.x for cell in across), reverse=True)
    assert [cell.x for cell in back] == sorted(cell.x for cell in back)


def test_panels_take_universes_from_the_bottom_up(full_pyramid):
    """On a large face: bottom left, bottom right, then the panel above them."""
    starts = []
    for face in full_pyramid.faces:
        panels = sorted(face.panels, key=lambda panel: (panel.corner.y, panel.corner.x))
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
