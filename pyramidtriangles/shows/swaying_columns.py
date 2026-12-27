from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class SwayingColumns(PatternShow):
    """Hexagons that line up in columns, slide apart and come together again."""

    design = Design(
        name='design-0021',
        shape='hexagons',
        movement='counter_scroll',
        paint='glow',
        palette=Palette('split opposites of 172°', '#04231f', ('#46ffe8', '#bf0e79', '#f26010', '#187f8c'), '#e0fffb'),
        tempo=0.61,
        options=Options(direction=3, turn=-1, size=0.74, arms=1, seed=21),
    )

    @staticmethod
    def description() -> str:
        return 'columns of hexagons slide apart and together'
