import pytest

from pyramidtriangles.color import HSV
from pyramidtriangles.shows import HSVKnob, Knobs, ValueKnob

MIN_SIZE = 1
MAX_SIZE = 8


@pytest.fixture
def knobs():
    k = Knobs()
    k.register('Speed', ValueKnob(default=1.0, min=0.5, max=2.0, step=0.5))
    k.register('Color', HSVKnob(default=HSV(0.5, 1.0, 1.0)))
    return k


def test_defaults_then_updates(knobs):
    assert knobs['Speed'] == 1.0
    knobs['Speed'] = 2.0
    assert knobs['Speed'] == 2.0

    knobs['Color'] = HSV(0.25, 1.0, 1.0)
    assert knobs['Color'].hsv == (0.25, 1.0, 1.0)


def test_unknown_knob_update_is_ignored(knobs):
    knobs['Missing'] = 1.0
    assert knobs['Speed'] == 1.0
    assert 'Missing' not in list(knobs)


@pytest.mark.parametrize(('name', 'value'), [('Speed', HSV(0.25, 1.0, 1.0)), ('Speed', 'fast'), ('Color', 0.5)])
def test_a_knob_rejects_other_types(knobs, name, value):
    """A show would crash later if it got a number instead of a color."""
    before = knobs[name]
    with pytest.raises(TypeError):
        knobs[name] = value
    assert knobs[name] is before


def test_invalid_registration(knobs):
    with pytest.raises(ValueError, match='already registered'):
        knobs.register('Speed', ValueKnob(default=1, min=0, max=2, step=1))
    with pytest.raises(ValueError, match='empty name'):
        knobs.register('', ValueKnob(default=1, min=0, max=2, step=1))


def test_json_array(knobs):
    speed, color = knobs.json_array
    assert (speed['name'], speed['type'], speed['value']['default']) == ('Speed', 'ValueKnob', 1.0)
    assert (color['name'], color['type']) == ('Color', 'HSVKnob')
    assert color['value']['default'] == {'h': 0.5, 's': 1.0, 'v': 1.0}

    # describing the knobs doesn't disturb their values, and can be repeated
    assert knobs['Color'].hsv == (0.5, 1.0, 1.0)
    assert knobs.json_array == [speed, color]


def test_json_array_has_settings(knobs):
    default, setting = {'h': 0.5, 's': 1.0, 'v': 1.0}, {'h': 0.25, 's': 1.0, 'v': 1.0}
    knobs.apply_settings({'Color': setting})
    speed, color = knobs.json_array
    assert 'setting' not in speed
    assert (color['value']['default'], color['setting']) == (default, setting)

    knobs['Color'].s = 0.5  # some shows change the color as they run, which isn't what the person chose
    assert knobs.json_array == [speed, color]


def test_json_array_keeps_the_default_that_a_show_changes(knobs):
    before = knobs.json_array
    knobs['Color'].s = 0.5
    assert knobs.json_array == before


def test_apply_settings(knobs):
    settings = {'Speed': 2, 'Color': {'h': 0.25, 's': 1, 'v': 0.5}}
    knobs.apply_settings(settings)
    assert knobs['Speed'] == settings['Speed']
    assert knobs['Color'].hsv == tuple(settings['Color'].values())


def test_apply_settings_without_hue(knobs):
    """The web page sends a null hue for black, white and grays."""
    knobs.apply_settings({'Color': {'h': None, 's': 0, 'v': 1}})
    assert knobs['Color'].hsv == (0, 0, 1)


@pytest.mark.parametrize(
    'settings',
    [
        {'Missing': 1},
        {'Speed': {'h': 0.5, 's': 1.0, 'v': 1.0}},
        {'Speed': 'fast'},
        {'Color': 0.5},
        {'Color': {'h': 0.5}},
        {'Color': {'h': 'red', 's': 1.0, 'v': 1.0}},
        {'Color': {'h': 1.5, 's': 1.0, 'v': 1.0}},
    ],
)
def test_apply_settings_skips_what_does_not_fit(knobs, settings):
    before = knobs['Speed'], knobs['Color'].hsv
    knobs.apply_settings(settings)
    assert (knobs['Speed'], knobs['Color'].hsv) == before


@pytest.mark.parametrize(
    ('step', 'value', 'expected'),
    [
        (1, MAX_SIZE * 1000, MAX_SIZE),
        (1, MIN_SIZE - 1, MIN_SIZE),
        (1, float(MAX_SIZE), MAX_SIZE),
        (1, MIN_SIZE + 0.9, MIN_SIZE + 1),
        (0.5, MIN_SIZE + 0.5, MIN_SIZE + 0.5),
        (0.5, MAX_SIZE + 0.5, MAX_SIZE),
    ],
)
def test_values_are_fitted_to_the_knob(step, value, expected):
    knobs = Knobs()
    knobs.register('Size', ValueKnob(default=MIN_SIZE, min=MIN_SIZE, max=MAX_SIZE, step=step))
    knobs['Size'] = value
    assert knobs['Size'] == expected
    if isinstance(step, int):
        assert isinstance(knobs['Size'], int)  # shows use these in range()
