from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class LightAroundTheCutTriangle(PatternShow):
    """A broad light that turns around a large triangle, which is cut into smaller ones."""

    design = Design(
        name='design-0155',
        shape='cut_triangles',
        movement='whirl',
        paint='glow',
        palette=Palette('split opposites of 354°', '#130216', ('#ff142c', '#27bf67', '#27a6f2', '#8c1b09'), '#ffe0e4'),
        tempo=0.79,
        options=Options(direction=0, turn=-1, size=1.47, arms=1, seed=155),
    )

    @staticmethod
    def description() -> str:
        return 'a light turns around a triangle cut into smaller ones'
