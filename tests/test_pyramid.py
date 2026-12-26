import pytest

from pyramidtriangles.color import RGB
from pyramidtriangles.grid import Coordinate, Position, edge_neighbors, hexagon, inset

RED = RGB(255, 0, 0)
RED_RGBW = (255, 0, 0, 0)


def test_single_pyramid_shape(pyramid):
    assert len(pyramid.faces) == 1
    assert len(pyramid.cells) == len(pyramid.panel) == 121


def test_full_pyramid_shape(full_pyramid):
    assert [len(face.panels) for face in full_pyramid.faces] == [3, 3, 1]
    assert len(full_pyramid.cells) == 7 * 121
    assert len(full_pyramid.panel) == 121


def test_addresses_are_unique(full_pyramid):
    addresses = [addr for cell in full_pyramid.cells for addr in cell.addresses]
    assert len(addresses) == len(set(addresses)) == 7 * 121 * 8


def test_panel_is_replicated_to_every_panel(full_pyramid):
    full_pyramid.panel.set(Coordinate(0, 0), RED)

    model = full_pyramid.panel.model
    for face in full_pyramid.faces:
        for panel in face.panels:
            cell = face[panel.geom.origin]
            assert {model.at(addr) for addr in cell.addresses} == {RED_RGBW}
    # one cell of 8 pixels on each of 7 panels, with only the red channel lit
    assert sum(model.lit_by_universe().values()) == 7 * 8


@pytest.mark.xfail(strict=True, reason='Face.build() puts the bottom right panel at x=88, outside the 65 wide face')
def test_full_face_panels_fit_within_face(full_pyramid):
    face = full_pyramid.faces[0]
    assert all(cell.coordinate in face.geom for cell in face.cells)


def test_face_is_mirrored_to_second_face(full_pyramid):
    # Uses the bottom left corner of the top panel. The bottom panels aren't mirrored properly, see above.
    full_pyramid.face.set(Coordinate(22, 22), RED)

    model = full_pyramid.face.model
    left, right, _ = full_pyramid.faces
    assert {model.at(addr) for addr in left[Coordinate(22, 22)].addresses} == {RED_RGBW}
    assert {model.at(addr) for addr in right[Coordinate(42, 22)].addresses} == {RED_RGBW}
    assert sum(model.lit_by_universe().values()) == 2 * 8


def test_clear(pyramid):
    pyramid.clear(RED)
    assert pyramid.face.model.lit_by_universe()
    pyramid.clear()
    assert not pyramid.face.model.lit_by_universe()


@pytest.mark.parametrize('value, expected', [(-1.0, 0.0), (0.5, 0.5), (2.0, 1.0)])
def test_brightness_is_clamped(pyramid, value, expected):
    pyramid.brightness = value
    assert pyramid.brightness == expected


def test_hexagon_in_the_middle(pyramid):
    cells = list(pyramid.face.select(hexagon(Position(6, 6))))
    assert len(set(cells)) == 6
    # each cell shares an edge with the next, all the way around
    for cell, following in zip(cells, cells[1:] + cells[:1]):
        assert following in pyramid.face.select(edge_neighbors(cell.position))


def test_hexagon_works_from_every_cell(pyramid, full_pyramid):
    """Hexagons which run off the grid are cut short."""
    for grid in (pyramid.face, full_pyramid.face):
        for cell in grid.cells:
            cells = list(grid.select(hexagon(cell.position)))
            assert cells[0] == cell
            assert len(cells) <= 6


def test_insets_cover_each_cell_once(pyramid):
    rings = [list(pyramid.face.select(inset(distance))) for distance in range(11)]
    cells = [cell for ring in rings for cell in ring]
    assert len(cells) == len(set(cells)) == len(pyramid.face)
