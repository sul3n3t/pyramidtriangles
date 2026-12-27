from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class FoldedBeamsOfLight(PatternShow):
    """Light that runs along the three folded beams of an impossible triangle."""

    design = Design(
        name='design-0318',
        shape='beams',
        movement='ripple',
        paint='light',
        palette=Palette('indigo cloth', '#060a24', ('#2f4fd8', '#dfe8ff', '#5f8bff', '#12308f'), '#ffffff'),
        tempo=0.77,
        options=Options(direction=2, turn=1, size=1.24, arms=3, seed=318),
    )

    @staticmethod
    def description() -> str:
        return 'light runs along the beams of an impossible triangle'
