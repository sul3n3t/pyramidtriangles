from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class TurningComma(PatternShow):
    """A thick hook that turns around the middle, until a slanted wave wipes it away."""

    design = Design(
        name='design-0377',
        shape='cubes',
        movement='whirl',
        paint='light',
        palette=Palette('neighbors of 284°', '#170218', ('#bd0cff', '#bf42ad', '#f2408d', '#3c198c'), '#f7e0ff'),
        tempo=0.89,
        options=Options(direction=2, turn=-1, size=1.59, arms=1, seed=377),
        phrase=8.3,
        second='invert',
    )

    @staticmethod
    def description() -> str:
        return 'a thick hook turns until a wave wipes it away'
