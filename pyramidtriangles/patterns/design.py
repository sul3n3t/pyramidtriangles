"""
A design is a pattern made of a shape, a movement, a palette and a way to paint.
"""

from collections.abc import Callable
from functools import lru_cache
from random import Random
from typing import Any, NamedTuple

from ..color import Color
from ..grid import Pyramid
from ..shows._motif import MotifShow, blend, ease
from .movements import FROM_MIDDLE, HEIGHT, MOVEMENTS, TO_CORNER, Options
from .palettes import TONES, Palette, colors, random_palette
from .shapes import BACKGROUND, SHAPES, Part, divide

FRAME_DELAY = 1 / 12  # seconds
FADE = 0.5  # seconds in which a piece changes to the next phrase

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
PAINT_WEIGHTS = (3, 1, 3)  # the critic approved no design with `swap` so far


class Design(NamedTuple):
    """Everything that is needed to draw a pattern again."""

    name: str
    shape: str
    movement: str
    paint: str
    palette: Palette
    tempo: float  # 1 is medium speed
    options: Options
    # A design plays in phrases. Each starts its movement again with new options, so that the design keeps changing.
    phrase: float = 0.0  # length in seconds, or 0 for a single phrase without an end
    second: str = ''  # the movement of every other phrase, which can be the same as the first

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


# Movements that suit most shapes, because they keep pieces whole. The others often spoil a design that they take over.
TAKEOVERS = ('invert', 'bloom', 'slither', 'counter_scroll', 'whirl', 'ripple')


def random_options(random: Random, seed: int) -> Options:
    """Picks options for one phrase."""
    return Options(
        direction=random.randint(0, FROM_MIDDLE),
        turn=random.choice((-1, 1)),
        size=round(random.uniform(0.6, 1.6), 2),
        arms=random.randint(1, 3),
        seed=seed,
    )


def random_design(seed: int) -> Design:
    """Picks each part of a design at random. The same seed always gives the same design."""
    random = Random(seed)
    shape = random.choice(list(SHAPES))
    movement = random.choice(list(MOVEMENTS))
    return Design(
        name=f'design-{seed:04}',
        shape=shape,
        movement=movement,
        paint=random.choices(list(PAINTS), PAINT_WEIGHTS)[0],
        palette=random_palette(random),
        tempo=round(random.uniform(0.6, 1.6), 2),
        options=random_options(random, seed),
        phrase=random.choice((0.0, round(random.uniform(6, 10), 1))),
        second=random.choice((movement, random.choice(TAKEOVERS))),
    )


@lru_cache(maxsize=64)  # every cell and frame of a phrase needs the same ones
def phrase_options(options: Options, phrase: int) -> Options:
    """Picks new options for each phrase, so that a movement isn't the same when it returns."""
    if phrase == 0:
        return options
    return random_options(Random(f'{options.seed} {phrase}'), options.seed + phrase)


class DesignShow(MotifShow, disable=True):
    """Draws a design. It isn't in the list of shows, because it can't start without one."""

    def __init__(self, pyramid: Pyramid, design: Design):
        super().__init__(pyramid, FRAME_DELAY)
        self.design = design
        self.parts = divide(SHAPES[design.shape], self.spots)
        self.palette = colors(design.palette)

    def color(self, part: Part, time: float, phrase: int) -> Color:
        """Tells the color of a cell while a phrase plays."""
        design = self.design
        background, tones, accent = self.palette
        movement = MOVEMENTS[design.second if phrase % 2 else design.movement]
        options = phrase_options(design.options, phrase)
        # Each phrase starts its movement from the beginning.
        level = movement(part, (time - phrase * design.phrase) * design.tempo, options)
        return PAINTS[design.paint](background, tones[part.tone], tones[(part.tone + 1) % TONES], accent, level)

    def draw(self, time: float):
        length = self.design.phrase
        for part in self.parts:
            if part.tone is BACKGROUND:
                color = self.palette[0]
            elif not length:
                color = self.color(part, time, 0)
            else:
                # A new phrase starts at the top, and takes a second and a half to reach the bottom.
                late = 1.5 * (part.y + TO_CORNER) / HEIGHT
                phrase, elapsed = divmod(max(time - late, 0.0), length)
                color = self.color(part, time, int(phrase))
                if phrase and elapsed < FADE:
                    color = blend(self.color(part, time, int(phrase) - 1), color, ease(elapsed / FADE))
            self.grid.set(part.spot.cell, color)
