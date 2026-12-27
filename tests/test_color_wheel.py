from itertools import pairwise

import pytest

from pyramidtriangles.dudek.HelperFunctions import gradient_wheel, maxColor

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
    assert gradient_wheel(section * SECTION).rgb == rgb


def test_wheel_has_no_jumps():
    colors = [gradient_wheel(c).rgb for c in range(maxColor + 1)]
    for before, after in pairwise(colors):
        assert all(abs(a - b) <= 1 for a, b in zip(before, after, strict=True))


def test_intensity_dims_the_color():
    assert gradient_wheel(0, 0.5).hsv == (0, 1, 0.5)
