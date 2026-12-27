from ..color import Color
from ..grid import Pyramid
from ..patterns.blending import blend, ease
from ..patterns.design import PAINTS, Design, phrase_options
from ..patterns.movements import HEIGHT, MOVEMENTS, TO_CORNER
from ..patterns.palettes import TONES, colors
from ..patterns.shapes import BACKGROUND, SHAPES, Part, divide
from . import HSVKnob
from ._motif import MotifShow

FRAME_DELAY = 1 / 12  # seconds
FADE = 0.5  # seconds in which a piece changes to the next phrase

TONE_NAMES = ('First Color', 'Second Color', 'Third Color', 'Fourth Color')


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


class PatternShow(DesignShow, disable=True):
    """
    Base class for a show made from a design that the pattern generator came up with.

    A subclass sets `design`. It gets a knob for each color that the design uses, and one for the speed.
    """

    design: Design

    def __init__(self, pyramid: Pyramid):
        super().__init__(pyramid, self.design)

        background, tones, accent = self.palette
        used = {part.tone for part in self.parts}
        if self.design.paint != 'glow' or BACKGROUND in used:
            self.knobs.register('Background Color', HSVKnob(default=background))
        for tone in sorted(used - {BACKGROUND}):
            self.knobs.register(TONE_NAMES[tone], HSVKnob(default=tones[tone]))
        if self.design.paint == 'glow':
            self.knobs.register('Highlight Color', HSVKnob(default=accent))

    def draw(self, time: float):
        background, tones, accent = self.palette
        # A color without a knob stays as it is, because the design never shows it.
        self.palette = (
            self.knobs.get('Background Color', background),
            [self.knobs.get(name, tone) for name, tone in zip(TONE_NAMES, tones, strict=True)],
            self.knobs.get('Highlight Color', accent),
        )
        super().draw(time)
