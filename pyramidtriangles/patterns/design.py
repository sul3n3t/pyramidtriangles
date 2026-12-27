"""
A design is a pattern made of a shape, a movement, a palette and a way to paint.
"""

from collections.abc import Callable
from random import Random
from typing import Any, NamedTuple

from ..color import Color
from ..grid import Pyramid
from ..shows._motif import MotifShow, blend
from .movements import FROM_MIDDLE, MOVEMENTS, Options
from .palettes import TONES, Palette, colors, random_palette
from .shapes import BACKGROUND, SHAPES, divide

FRAME_DELAY = 1 / 12  # seconds

type Paint = Callable[[Color, Color, Color, Color, float], Color]


def light(background: Color, tone: Color, next_tone: Color, accent: Color, level: float) -> Color:
    """Lights the shape on a dark panel."""
    return blend(background, tone, level)


def swap(background: Color, tone: Color, next_tone: Color, accent: Color, level: float) -> Color:
    """Changes each color to the next one. It goes through dark, because mixing two colors often makes gray or brown."""
    return blend(background, tone, 1 - 2 * level) if level < 0.5 else blend(background, next_tone, 2 * level - 1)


def glow(background: Color, tone: Color, next_tone: Color, accent: Color, level: float) -> Color:
    """Keeps the shape dimly lit, and brightens it up to the accent."""
    return blend(tone.scale(0.25 + 0.75 * level), accent, (level - 0.75) * 2)


PAINTS: dict[str, Paint] = {paint.__name__: paint for paint in (light, swap, glow)}


class Design(NamedTuple):
    """Everything that is needed to draw a pattern again."""

    name: str
    shape: str
    movement: str
    paint: str
    palette: Palette
    tempo: float  # 1 is medium speed
    options: Options

    def to_json(self) -> dict[str, Any]:
        return self._asdict() | {'palette': self.palette._asdict(), 'options': self.options._asdict()}

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> Design:
        palette = Palette(**data['palette'])
        return cls(
            **data
            | {
                'palette': palette._replace(tones=tuple(palette.tones)),  # JSON has no tuples
                'options': Options(**data['options']),
            }
        )


def random_design(seed: int) -> Design:
    """Picks each part of a design at random. The same seed always gives the same design."""
    random = Random(seed)
    return Design(
        name=f'design-{seed:04}',
        shape=random.choice(list(SHAPES)),
        movement=random.choice(list(MOVEMENTS)),
        paint=random.choice(list(PAINTS)),
        palette=random_palette(random),
        tempo=round(random.uniform(0.6, 1.6), 2),
        options=Options(
            direction=random.randint(0, FROM_MIDDLE),
            turn=random.choice((-1, 1)),
            size=round(random.uniform(0.6, 1.6), 2),
            arms=random.randint(1, 3),
            seed=seed,
        ),
    )


class DesignShow(MotifShow, disable=True):
    """Draws a design. It isn't in the list of shows, because it can't start without one."""

    def __init__(self, pyramid: Pyramid, design: Design):
        super().__init__(pyramid, FRAME_DELAY)
        self.design = design
        self.parts = divide(SHAPES[design.shape], self.spots)

    def draw(self, time: float):
        movement = MOVEMENTS[self.design.movement]
        paint = PAINTS[self.design.paint]
        background, tones, accent = colors(self.design.palette)

        for part in self.parts:
            if part.tone is BACKGROUND:
                color = background
            else:
                level = movement(part, time * self.design.tempo, self.design.options)
                color = paint(background, tones[part.tone], tones[(part.tone + 1) % TONES], accent, level)
            self.grid.set(part.spot.cell, color)
