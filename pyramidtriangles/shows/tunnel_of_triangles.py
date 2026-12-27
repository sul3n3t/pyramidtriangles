from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class TunnelOfTriangles(PatternShow):
    """Nested triangles that light up from the edge to the middle, and then split and turn."""

    design = Design(
        name='design-0307',
        shape='rings',
        movement='whirl',
        paint='light',
        palette=Palette('northern lights', '#03101c', ('#2dffa0', '#1f8fff', '#b04dff', '#0fd6d0'), '#eafff8'),
        tempo=1.08,
        options=Options(direction=2, turn=-1, size=1.28, arms=3, seed=307),
        phrase=9.6,
        second='whirl',
    )

    @staticmethod
    def description() -> str:
        return 'nested triangles light up like a tunnel, then split and turn'
