from ..grid import Pyramid
from ..patterns.design import Design, DesignShow
from ..patterns.shapes import BACKGROUND
from . import HSVKnob

TONE_NAMES = ('First Color', 'Second Color', 'Third Color', 'Fourth Color')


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
