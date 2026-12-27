from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class LanternAroundTheMosaic(PatternShow):
    """Two lights that run around the panel, and wake up a mosaic of cut triangles as they pass."""

    design = Design(
        name='design-0033',
        shape='cut_triangles',
        movement='endless_lap',
        paint='glow',
        palette=Palette('alhambra tile', '#04143a', ('#0fb5c9', '#ffb648', '#0a4fd0', '#1fa36a'), '#e8f6ff'),
        tempo=1.08,
        options=Options(direction=0, turn=1, size=1.57, arms=2, seed=33),
    )

    @staticmethod
    def description() -> str:
        return 'two lights run around the panel and wake up a mosaic'
