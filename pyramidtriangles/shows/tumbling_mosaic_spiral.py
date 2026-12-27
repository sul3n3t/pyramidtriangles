from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class TumblingMosaicSpiral(PatternShow):
    """Curved arms of colored stones that turn around the middle."""

    design = Design(
        name='design-0124',
        shape='diamonds',
        movement='whirl',
        paint='light',
        palette=Palette('roman marble', '#2a0610', ('#8e1230', '#0f7a55', '#ffb52e', '#fff1dc'), '#ffffff'),
        tempo=1.02,
        options=Options(direction=2, turn=-1, size=0.92, arms=2, seed=124),
    )

    @staticmethod
    def description() -> str:
        return 'curved mosaic arms turn around the middle'
