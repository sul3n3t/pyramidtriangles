"""Checks the parts that patterns are made of, and the tools around the critic."""

import json
from functools import partial
from itertools import islice, product

import numpy as np
import pytest

from pyramidtriangles.color import HSV
from pyramidtriangles.grid import Pyramid
from pyramidtriangles.model.null import NullModel
from pyramidtriangles.patterns import workshop
from pyramidtriangles.patterns.design import Design, random_design
from pyramidtriangles.patterns.measure import distance, measure, record, signature
from pyramidtriangles.patterns.movements import FROM_MIDDLE, MOVEMENTS, Options
from pyramidtriangles.patterns.palettes import TONES
from pyramidtriangles.patterns.shapes import BACKGROUND, SHAPES, divide
from pyramidtriangles.patterns.spots import spots
from pyramidtriangles.preview import play
from pyramidtriangles.shows import HSVKnob, load_shows, random_shows
from pyramidtriangles.shows._pattern import DesignShow, PatternShow
from pyramidtriangles.shows.random_cells import Random
from pyramidtriangles.shows.strobe import Strobe
from pyramidtriangles.shows.three_color_cascade import ThreeColorCascade
from pyramidtriangles.shows.top_down import TopDown
from pyramidtriangles.shows.wheel_of_stars import WheelOfStars

SEEDS = range(20)
GOOD_SHOWS = [
    'Cosmati',
    'EmberArms',
    'FoldedBeamsOfLight',
    'HempLeaf',
    'ImpossibleTriangle',
    'LanternAroundTheMosaic',
    'LightAroundTheCutTriangle',
    'NasridBirds',
    'OpeningFlower',
    'PetalsInTurn',
    'ReversibleCubes',
    'Scales',
    'SnakeOfStars',
    'SwayingColumns',
    'Tetractys',
    'ThreeCommas',
    'Tortoiseshell',
    'TripleSpiral',
    'TumblingMosaicSpiral',
    'TunnelOfTriangles',
    'TurningComma',
    'WheelOfStars',
]
GOOD_SCORES = dict.fromkeys(workshop.SCORES, workshop.LOWEST_AVERAGE)


@pytest.fixture(scope='module')
def panel_spots():
    return spots(Pyramid.build_single(NullModel()).panel)


@pytest.mark.parametrize('shape', SHAPES)
def test_shapes_use_colors_of_the_palette(shape, panel_spots):
    tones = {part.tone for part in divide(SHAPES[shape], panel_spots)}
    assert tones <= {BACKGROUND, *range(TONES)}
    assert tones != {BACKGROUND}


@pytest.mark.parametrize('movement', MOVEMENTS)
def test_movements_stay_between_dark_and_lit(movement, panel_spots):
    parts = divide(SHAPES['hexagons'], panel_spots)
    times = [n / 4 for n in range(80)]
    options = [
        Options(direction, turn, size)
        for direction, turn, size in product((0, FROM_MIDDLE), (-1, 1), (0.6, 1.6))  # smallest and largest
    ]
    levels = [MOVEMENTS[movement](part, time, choice) for choice in options for time in times for part in parts]
    assert min(levels) >= 0
    assert max(levels) <= 1
    assert max(levels) - min(levels) > 1 / 2


@pytest.mark.parametrize('seed', SEEDS)
def test_design_survives_json(seed):
    design = random_design(seed)
    assert design == random_design(seed)
    assert Design.from_json(json.loads(json.dumps(design.to_json()))) == design


def test_design_without_phrases_still_loads():
    old = random_design(1).to_json()
    del old['phrase'], old['second']
    assert Design.from_json(old).phrase == 0


def test_phrases_keep_a_design_changing():
    """The movement alone repeats, and new options in each phrase stop that."""
    design = random_design(1)._replace(shape='hexagons', movement='whirl', second='whirl', phrase=6.0)
    assert measure(record(partial(DesignShow, design=design._replace(phrase=0.0)))).repeats > 0
    assert measure(record(partial(DesignShow, design=design))).repeats == 0


def test_some_designs_have_phrases_and_some_do_not():
    assert {random_design(seed).phrase > 0 for seed in SEEDS} == {True, False}


PATTERN_SHOWS = [cls for _, cls in load_shows() if issubclass(cls, PatternShow)]


@pytest.mark.parametrize('show_cls', PATTERN_SHOWS)
def test_pattern_show_draws_its_design(show_cls):
    design = partial(DesignShow, design=show_cls.design)
    assert list(play(show_cls, 5.0)) == list(play(design, 5.0))


@pytest.mark.parametrize('show_cls', PATTERN_SHOWS)
def test_each_color_of_a_pattern_show_matters(show_cls, pyramid):
    def frames(changed: str = ''):
        def new_show(pyramid):
            show = show_cls(pyramid)
            if changed:
                show.knobs[changed] = HSV(0.123, 0.456, 0.789)  # none of the designs use it
            return show

        return [frame.colors for frame in play(new_show, 5.0)]

    names = [name for name, knob in show_cls(pyramid).knobs.controls.items() if isinstance(knob, HSVKnob)]
    assert len(names) >= 3
    default = frames()
    assert [name for name in names if frames(name) == default] == []


def test_three_color_cascade_is_not_in_the_random_rotation():
    assert ThreeColorCascade in dict(load_shows()).values()
    rotation = {name for name, _ in islice(random_shows(), 20 * len(load_shows()))}
    assert ThreeColorCascade.__name__ not in rotation
    assert WheelOfStars.__name__ in rotation


def test_designs_are_not_shows():
    assert 'DesignShow' not in dict(load_shows())


@pytest.mark.parametrize('name', GOOD_SHOWS)
def test_limits_allow_good_shows(name):
    assert measure(record(dict(load_shows())[name])).problems() == []


@pytest.mark.parametrize(('show_cls', 'problem'), [(Strobe, 'flicker'), (TopDown, 'speed'), (Random, 'brightness')])
def test_limits_catch_bad_shows(show_cls, problem):
    assert any(found.startswith(problem) for found in measure(record(show_cls)).problems())


def signature_of(design: Design):
    return signature(record(partial(DesignShow, design=design)))


def test_distance_finds_variations_of_one_idea():
    design = random_design(4)._replace(shape='hexagons', movement='slither')
    first = signature_of(design)
    assert distance(first, first) == pytest.approx(0)

    turned = design._replace(options=design.options._replace(direction=(design.options.direction + 1) % 3))
    assert distance(first, signature_of(turned)) < workshop.NEARLY_THE_SAME

    other = design._replace(shape='rings', movement='whirl')
    assert distance(first, signature_of(other)) > workshop.NEARLY_THE_SAME


def test_distance_of_a_still_pattern_is_a_number():
    still = signature(np.full((60, 121, 3), 0.5))
    assert 0 <= distance(still, still) <= 1


def write_run(directory, designs, reviews):
    kept = [{'design': design.to_json()} for design in designs]
    (directory / 'designs.json').write_text(json.dumps({'kept': kept, 'dropped': []}))
    (directory / 'reviews.json').write_text(json.dumps(reviews))


def review(approved=True, **changes):
    return {'scores': GOOD_SCORES, 'approved': approved, 'title': 'Title', 'comment': 'Comment'} | changes


def test_finish_collects_approved_designs(tmp_path):
    good, bad = random_design(1), random_design(2)
    write_run(tmp_path, [good, bad], {good.name: review(), bad.name: review(approved=False)})
    workshop.finish(tmp_path)
    approved = json.loads((tmp_path / 'approved.json').read_text())
    assert [item['design']['name'] for item in approved] == [good.name]
    assert (tmp_path / f'{good.name}.gif').exists()


@pytest.mark.parametrize(
    ('reviews', 'problem'),
    [
        ({}, 'has no review'),
        ({'design-0001': review(), 'design-9999': review()}, 'is not one of the designs'),
        ({'design-0001': review(scores=GOOD_SCORES | {'color': 11})}, 'whole number from 1 to 10'),
        ({'design-0001': review(scores=GOOD_SCORES | {'color': workshop.LOWEST_SCORE - 1})}, 'score under'),
        ({'design-0001': review(scores=GOOD_SCORES | {'color': workshop.LOWEST_SCORE})}, 'average under'),
        ({'design-0001': review(scores=GOOD_SCORES | {'color': True})}, 'whole number from 1 to 10'),
        ({'design-0001': review(comment='')}, 'needs a comment'),
        ({'design-0001': review(title='')}, 'without a title'),
        ({'design-0001': []}, 'needs "scores"'),
        ({'design-0001': review(scores=None)}, 'needs "scores"'),
    ],
)
def test_finish_refuses_bad_reviews(tmp_path, reviews, problem):
    write_run(tmp_path, [random_design(1)], reviews)
    with pytest.raises(SystemExit, match=problem):
        workshop.finish(tmp_path)
    assert not (tmp_path / 'approved.json').exists()


def test_finish_forgets_a_withdrawn_approval(tmp_path):
    design = random_design(1)
    write_run(tmp_path, [design], {design.name: review()})
    workshop.finish(tmp_path)
    write_run(tmp_path, [design], {design.name: review(approved=False)})
    workshop.finish(tmp_path)
    assert json.loads((tmp_path / 'approved.json').read_text()) == []
    assert not list(tmp_path.glob('*.gif'))


def test_make_never_mixes_two_runs(tmp_path):
    write_run(tmp_path, [random_design(1)], {'design-0001': review()})
    with pytest.raises(SystemExit, match='already has designs'):
        workshop.make(tmp_path, first_seed=2, count=1)

    workshop.finish(tmp_path)
    with pytest.raises(SystemExit, match='pick others: design-0001'):
        workshop.make(tmp_path / 'next', first_seed=0, count=5, earlier=tmp_path / 'approved.json')


def test_make_adds_designs_of_an_earlier_run(tmp_path):
    earlier = random_design(1)
    write_run(tmp_path, [earlier], {earlier.name: review()})
    workshop.finish(tmp_path)

    run = tmp_path / 'next'
    workshop.make(run, first_seed=2, count=3, earlier=tmp_path / 'approved.json')
    kept = [item['design']['name'] for item in json.loads((run / 'designs.json').read_text())['kept']]
    assert kept[0] == earlier.name
    assert all((run / f'{name}.png').exists() for name in kept)
    assert json.loads((run / 'reviews.json').read_text()) == {earlier.name: review()}


def test_finish_refuses_near_duplicates(tmp_path):
    design = random_design(1)
    copy = design._replace(name='copy', tempo=design.tempo + 0.01)
    write_run(tmp_path, [design, copy], {design.name: review(), copy.name: review()})
    with pytest.raises(SystemExit, match='pick a favorite'):
        workshop.finish(tmp_path)
