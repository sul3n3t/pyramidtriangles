from itertools import pairwise

import pytest

from pyramidtriangles.dudek.HelperFunctions import gradient_wheel, maxColor, white_wheel

FULL = 255
SECTION = maxColor // 6  # the wheel has six sections, each fading one channel in or out


@pytest.mark.parametrize(
    ('section', 'rgb'),
    [
        (0, (FULL, 0, 0)),
        (1, (FULL, FULL, 0)),
        (2, (0, FULL, 0)),
        (3, (0, FULL, FULL)),
        (4, (0, 0, FULL)),
        (5, (FULL, 0, FULL)),
        (6, (FULL, 0, 0)),  # all the way around
    ],
)
def test_gradient_wheel_goes_through_the_rainbow(section, rgb):
    assert gradient_wheel(section * SECTION) == rgb


@pytest.mark.parametrize(
    ('section', 'rgb'),
    [
        (0, (FULL, 0, FULL)),
        (1, (FULL, FULL, 0)),
        (2, (0, FULL, FULL)),
        (3, (FULL, 0, FULL)),
    ],
)
def test_white_wheel_always_has_a_full_channel(section, rgb):
    assert white_wheel(section * SECTION, 1.0) == rgb


@pytest.mark.parametrize('wheel', [gradient_wheel, white_wheel])
def test_wheel_has_no_jumps(wheel):
    colors = [wheel(c, 1.0) for c in range(maxColor + 1)]
    for before, after in pairwise(colors):
        assert all(abs(a - b) <= 1 for a, b in zip(before, after, strict=True))


def test_intensity_dims_the_color():
    assert gradient_wheel(0, 0.5) == (FULL / 2, 0, 0)
