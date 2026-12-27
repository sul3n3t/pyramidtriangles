from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class EmberArms(PatternShow):
    """Three arms of glowing diamonds that turn, shrink into a pinwheel and reach out again."""

    design = Design(
        name='design-0208',
        shape='diamonds',
        movement='whirl',
        paint='light',
        palette=Palette('ember', '#140300', ('#ff3a00', '#ff8a00', '#c01200', '#ffd060'), '#fff2c8'),
        tempo=0.85,
        options=Options(direction=3, turn=1, size=1.42, arms=3, seed=208),
    )

    @staticmethod
    def description() -> str:
        return 'three glowing arms turn and reach for the corners'
