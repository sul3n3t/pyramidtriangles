from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class OpeningFlower(PatternShow):
    """A flower of hexagons that opens until it fills the panel, before a dark one opens in it."""

    design = Design(
        name='design-0180',
        shape='hexagons',
        movement='invert',
        paint='glow',
        palette=Palette('alhambra tile', '#04143a', ('#0fb5c9', '#ffb648', '#0a4fd0', '#1fa36a'), '#e8f6ff'),
        tempo=0.72,
        options=Options(direction=3, turn=-1, size=1.2, arms=1, seed=180),
    )

    @staticmethod
    def description() -> str:
        return 'a flower of hexagons opens, then a dark one opens in it'
