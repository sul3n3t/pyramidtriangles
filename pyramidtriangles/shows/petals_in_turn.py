from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class PetalsInTurn(PatternShow):
    """Large clusters of hexagons that light up one after another around the middle."""

    design = Design(
        name='design-0134',
        shape='clusters',
        movement='whirl',
        paint='light',
        palette=Palette('opposites of 10°', '#06031d', ('#ff3b15', '#3caabf', '#f28c34', '#19578c'), '#ffe5e0'),
        tempo=1.06,
        options=Options(direction=0, turn=-1, size=0.89, arms=3, seed=134),
    )

    @staticmethod
    def description() -> str:
        return 'petals light up one after another around the middle'
