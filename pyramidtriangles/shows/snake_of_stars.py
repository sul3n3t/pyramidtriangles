from ..patterns.design import Design
from ..patterns.movements import Options
from ..patterns.palettes import Palette
from ._pattern import PatternShow


class SnakeOfStars(PatternShow):
    """A chain of stars that swings from side to side, with a glint that runs along it."""

    design = Design(
        name='design-0041',
        shape='stars',
        movement='slither',
        paint='light',
        palette=Palette('thirds of 208°', '#041423', ('#1c95ff', '#bf1e74', '#99f234', '#0d2b8c'), '#e0f1ff'),
        tempo=1.26,
        options=Options(direction=0, turn=1, size=1.55, arms=1, seed=41),
    )

    @staticmethod
    def description() -> str:
        return 'a chain of stars swings like a snake'
