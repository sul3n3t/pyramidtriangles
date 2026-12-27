"""Checks the shows that draw a triangular motif, and the helpers they share."""

from collections import Counter
from itertools import islice

import pytest

from pyramidtriangles.color import HSV
from pyramidtriangles.grid import edge_neighbors
from pyramidtriangles.patterns.motifs import FRAME, SOLID, SPACING, color_index
from pyramidtriangles.patterns.spots import Rows, spots
from pyramidtriangles.shows import HSVKnob
from pyramidtriangles.shows._motif import MotifShow
from pyramidtriangles.shows.cosmati import Cosmati
from pyramidtriangles.shows.hemp_leaf import HempLeaf
from pyramidtriangles.shows.impossible_triangle import ImpossibleTriangle
from pyramidtriangles.shows.nasrid_birds import NasridBirds
from pyramidtriangles.shows.reversible_cubes import ReversibleCubes
from pyramidtriangles.shows.scales import Scales
from pyramidtriangles.shows.tetractys import BAR, Tetractys
from pyramidtriangles.shows.three_commas import ThreeCommas
from pyramidtriangles.shows.tortoiseshell import Tortoiseshell
from pyramidtriangles.shows.triple_spiral import TripleSpiral

MOTIF_SHOWS = [
    Cosmati,
    HempLeaf,
    ImpossibleTriangle,
    NasridBirds,
    ReversibleCubes,
    Scales,
    Tetractys,
    ThreeCommas,
    Tortoiseshell,
    TripleSpiral,
]
PANEL_ROWS = 11
HEXAGON_CELLS = 6
BIRD_CELLS = 7
STAR_CELLS = 12
TRIANGLE_CELLS = 4  # in the Tetractys
FRAMES = 60
UNUSED_COLOR = HSV(0.123, 0.456, 0.789)  # no show draws this


def at(show: MotifShow, spot):
    """The color of a spot that is sent to the lights."""
    return show.grid.model.at(spot.cell.addresses[0])


@pytest.mark.parametrize('layout', ['pyramid', 'full_pyramid'])
def test_spots_count_rows_from_each_edge(layout, request):
    found = spots(request.getfixturevalue(layout).panel)
    assert len({spot.rows for spot in found}) == PANEL_ROWS**2
    for spot in found:
        assert min(spot.rows) >= 0
        assert sum(spot.rows) == PANEL_ROWS - (1 if spot.is_up else 2)
        assert all(sum(point) == PANEL_ROWS for point in spot.points)
    assert sum(spot.x for spot in found) == pytest.approx(0)
    assert sum(spot.y for spot in found) == pytest.approx(0)


def test_rows_match_the_edges_of_the_panel(pyramid):
    for spot in spots(pyramid.panel):
        if spot.is_up:
            assert (spot.rows.bottom == 0) == spot.cell.is_bottom_edge
            assert (spot.rows.left == 0) == spot.cell.is_left_edge
            assert (spot.rows.right == 0) == spot.cell.is_right_edge


def test_moving_rows():
    assert Rows(1, 2, 3).move(1, -2) == Rows(1, 0, 3)


@pytest.mark.parametrize('show_cls', MOTIF_SHOWS)
def test_draws_every_cell_in_every_frame(show_cls, pyramid):
    """A cell that is left out would keep a color from an earlier frame."""
    show = show_cls(pyramid)
    show.grid.clear(UNUSED_COLOR)
    unused = at(show, show.spots[0])
    for _ in islice(show.next_frame(), FRAMES):
        assert unused not in {at(show, spot) for spot in show.spots}
        show.grid.clear(UNUSED_COLOR)


@pytest.mark.parametrize('show_cls', MOTIF_SHOWS)
def test_does_not_change_its_knobs(show_cls, pyramid):
    """Colors are mutable, and the knobs hand out the ones they hold."""
    show = show_cls(pyramid)
    before = {name: repr(value) for name, value in show.knobs.items()}
    list(islice(show.next_frame(), FRAMES))
    assert {name: repr(value) for name, value in show.knobs.items()} == before


@pytest.mark.parametrize('show_cls', MOTIF_SHOWS)
def test_uses_every_color_knob(show_cls, pyramid):
    """With all colors set to black, nothing may stay lit except the white in the middle of the Tetractys triangles."""
    show = show_cls(pyramid)
    black = HSV(0.0, 0.0, 0.0)
    for name, knob in show.knobs.controls.items():
        if isinstance(knob, HSVKnob):
            show.knobs[name] = black
    lit = set()
    for _ in islice(show.next_frame(), FRAMES):
        lit |= {spot.rows for spot in show.spots if any(at(show, spot))}
    if show_cls is Tetractys:
        assert all(not spot.is_up for spot in show.spots if spot.rows in lit)
    else:
        assert not lit


@pytest.mark.parametrize('show_cls', MOTIF_SHOWS)
def test_new_speed_does_not_move_the_picture(show_cls, pyramid, monkeypatch):
    """Only the time since the last frame may run at the new speed, however long the show has been running."""
    show = show_cls(pyramid)
    times = []
    monkeypatch.setattr(show, 'draw', times.append)
    frames = show.next_frame()
    list(islice(frames, FRAMES))
    fastest = show.speed_knob.max
    show.knobs[show.speed_name] = fastest
    next(frames)
    assert times[-1] - times[-2] == pytest.approx(show.frame_delay * fastest)


def test_cosmati_cuts(pyramid):
    """A triangle of n rows has n * n cells. Each cut halves the rows, and leaves three times as many triangles."""
    height = PANEL_ROWS - 3  # without the frame
    levels = Counter(level for _, level in Cosmati(pyramid).cuts)
    assert levels == {
        FRAME: PANEL_ROWS**2 - height**2,
        1: (height // 2) ** 2,
        2: 3 * (height // 4) ** 2,
        3: 9 * (height // 8) ** 2,
        SOLID: 3 * 9,  # what the third cut leaves of its 9 triangles, a single cell each
    }


def test_nasrid_birds_have_the_same_shape(pyramid):
    birds = Counter(middle for _, middle in NasridBirds(pyramid).birds)
    assert max(birds.values()) == BIRD_CELLS
    # A bird is only smaller where the edge of the panel cuts it off.
    assert all(min(middle) <= 1 for middle, cells in birds.items() if cells < BIRD_CELLS)


def test_hemp_leaf_stars_are_whole_away_from_the_edges(pyramid):
    stars = Counter(leaf.star for _, leaf in HempLeaf(pyramid).leaves if leaf)
    whole = [star for star, cells in stars.items() if cells == STAR_CELLS]
    assert sorted(whole) == [(4, 2, 5), (4, 5, 2), (7, 2, 2)]


def test_cube_sides_have_two_touching_cells(pyramid):
    show = ReversibleCubes(pyramid)
    for when in (1, 2):  # before and after the flip
        cubes = {}
        for entry in show.sides:
            cubes.setdefault((entry[0].hexagon, entry[when]), []).append(entry[0])
        for (middle, _), side in cubes.items():
            if min(middle) > 0:  # not cut off by the edge
                first, second = side
                assert second.cell in edge_neighbors(first.cell.coordinate)(pyramid.panel)


def test_tortoiseshell_groups_that_touch_have_different_colors(pyramid):
    show = Tortoiseshell(pyramid)
    groups = {spot.cell.coordinate: place.group for spot, place in show.places}
    assert max(Counter(groups.values()).values()) == 3 * HEXAGON_CELLS
    for coordinate, group in groups.items():
        for neighbor in filter(None, edge_neighbors(coordinate)(pyramid.panel)):
            other = groups[neighbor.coordinate]
            assert other == group or color_index(other) != color_index(group)


def test_tetractys_rows_strike_on_time(pyramid):
    """Small rounding errors add up over time, and must not make some rows strike a frame late."""
    show = Tetractys(pyramid)
    triangles = Counter(middle for _, middle in show.triangles if middle)
    assert sorted(triangles.values()) == [TRIANGLE_CELLS] * (1 + 2 + 3 + 4)

    # At this speed every strike falls on a frame, but the time of a frame can't be stored exactly.
    beats_per_minute = 50
    show.knobs['Beats per Minute'] = beats_per_minute
    frames_per_bar = round(BAR * 60 / beats_per_minute / show.frame_delay)
    middles = {4 - middle.bottom // SPACING: spot for spot, middle in show.triangles if middle == spot.rows}
    brightest = {}
    bars = 50
    for frame, _ in enumerate(islice(show.next_frame(), frames_per_bar * bars)):
        for row, spot in middles.items():
            now = at(show, spot)
            strike = brightest.setdefault(row, now)  # every row strikes in the first frame
            assert (now == strike) == (frame % (frames_per_bar / row) == 0), f'row {row}, frame {frame}'


def test_impossible_triangle_light_needs_two_laps(pyramid):
    show = ImpossibleTriangle(pyramid)
    assert len(set(Counter(number for _, number, _ in show.beams).values())) == 1  # equal beams
    positions = [position for _, _, position in show.beams]
    assert 0 <= min(positions) < 0.1
    assert 1.9 < max(positions) < 2
