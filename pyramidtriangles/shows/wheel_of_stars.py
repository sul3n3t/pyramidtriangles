from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class WheelOfStars(PatternShow):
    """Stars that light up in a turning wedge, and are grouped in another way in each phrase."""

    design = Design(
        name='design-0349',
        shape='stars',
        movement='whirl',
        paint='light',
        palette=Palette('ember', '#140300', ('#ff3a00', '#ff8a00', '#c01200', '#ffd060'), '#fff2c8'),
        tempo=0.87,
        options=Options(direction=2, turn=1, size=1.12, arms=1, seed=349),
        phrase=7.8,
        second='whirl',
    )

    @staticmethod
    def description() -> str:
        return 'stars light up in a turning wheel'
