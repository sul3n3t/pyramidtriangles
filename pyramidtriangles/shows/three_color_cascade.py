from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class ThreeColorCascade(PatternShow, debug=True):  # debug, to keep it out of the random rotation
    """Triangles that fall from the top, and change color in each third of the panel."""

    design = Design(
        name='design-0074',
        shape='sectors',
        movement='grow_by_rule',
        paint='glow',
        palette=Palette('split opposites of 43°', '#040c24', ('#ffca3e', '#0893bf', '#3606f2', '#8c8820'), '#fff7e0'),
        tempo=1.12,
        options=Options(direction=0, turn=1, size=0.77, arms=2, seed=74),
    )

    @staticmethod
    def description() -> str:
        return 'triangles fall and change color in each third of the panel'
