import pytest

from pyramidtriangles.randomcolor import COLOR_DICT, get_hue_range, random_color

DEGREES = 360


@pytest.mark.parametrize('hue', [0, 120, DEGREES])
def test_random_color_with_a_hue_in_degrees(hue):
    assert get_hue_range(hue) == (hue, hue)
    assert random_color(hue).h == hue / DEGREES


@pytest.mark.parametrize('hue', [None, -1, DEGREES + 1, 'not a color'])
def test_any_other_hue_allows_every_hue(hue):
    assert get_hue_range(hue) == (0, DEGREES)


def test_named_hue():
    assert get_hue_range('green') == COLOR_DICT['green'].hue_range
