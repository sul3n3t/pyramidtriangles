"""
Palettes for designs: some from art, and an endless number of random ones.
"""

from random import Random
from typing import NamedTuple

from ..color import HSV, Color, Hex

TONES = 4  # colors for the parts of a shape


class Palette(NamedTuple):
    name: str
    background: str
    tones: tuple[str, str, str, str]
    accent: str  # for the brightest moments


# fmt: off
FROM_ART = [
    #        name                 background  tones                                         accent
    Palette('roman marble',       '#2a0610', ('#8e1230', '#0f7a55', '#ffb52e', '#fff1dc'), '#ffffff'),
    Palette('snake scales',       '#052e3a', ('#00c2a0', '#0a6f7a', '#7be0b0', '#125a8c'), '#eafff2'),
    Palette('hemp violet',        '#150733', ('#d9b3ff', '#8d5bff', '#ff8ad8', '#4a2bd0'), '#ffffff'),
    Palette('greek clay',         '#2a0b06', ('#ff7a2f', '#fff0c8', '#a1260f', '#ffb06a'), '#ffffff'),
    Palette('alhambra tile',      '#04143a', ('#0fb5c9', '#ffb648', '#0a4fd0', '#1fa36a'), '#e8f6ff'),
    Palette('shrine lacquer',     '#1a0410', ('#ff3b30', '#ffd0b0', '#a30f2d', '#ffb01f'), '#fff4e0'),
    Palette('indigo cloth',       '#060a24', ('#2f4fd8', '#dfe8ff', '#5f8bff', '#12308f'), '#ffffff'),
    Palette('quilt',              '#1c0a14', ('#ff4b2e', '#ff9a1f', '#ff2f77', '#ffe0b0'), '#fff6e6'),
    Palette('northern lights',    '#03101c', ('#2dffa0', '#1f8fff', '#b04dff', '#0fd6d0'), '#eafff8'),
    Palette('ember',              '#140300', ('#ff3a00', '#ff8a00', '#c01200', '#ffd060'), '#fff2c8'),
]
# fmt: on

# Where the hues of a random palette are, as parts of the color wheel away from the first one.
HARMONIES = {
    'neighbors': (0.0, 0.07, 0.14, 0.93),
    'opposites': (0.0, 0.5, 0.05, 0.55),
    'split opposites': (0.0, 0.42, 0.58, 0.04),
    'thirds': (0.0, 1 / 3, 2 / 3, 0.05),
}


def _hsv(hue: float, saturation: float, value: float) -> Color:
    return HSV(hue % 1.0, saturation, value)


def random_palette(random: Random) -> Palette:
    """Picks a palette from art, or makes one from hues that go together."""
    if random.random() < 0.75:
        return random.choice(FROM_ART)

    name = random.choice(list(HARMONIES))
    hue = random.random()
    tones = [
        # Different brightnesses keep the tones apart, even where their hues are close.
        _hsv(hue + offset, random.uniform(0.65, 1.0), value)
        for offset, value in zip(HARMONIES[name], (1.0, 0.75, 0.95, 0.55), strict=True)
    ]
    # Blue to red. A dark yellow or green looks like mud.
    background = _hsv(random.uniform(0.6, 0.95), 0.9, random.uniform(0.06, 0.16))
    accent = _hsv(hue, 0.12, 1.0)
    return Palette(f'{name} of {round(hue * 360)}°', background.hex, tuple(tone.hex for tone in tones), accent.hex)


def colors(palette: Palette) -> tuple[Color, list[Color], Color]:
    """Returns the background, the tones and the accent, ready to draw with."""
    return Hex(palette.background), [Hex(tone) for tone in palette.tones], Hex(palette.accent)
