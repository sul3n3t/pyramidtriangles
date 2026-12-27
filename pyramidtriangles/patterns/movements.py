"""
Movements that work with any shape.

A movement is a function that says how brightly a cell is lit at a time, from 0 to 1. Add one to MOVEMENTS, and designs
can use it. Write it for a medium speed, because a design has a tempo of its own that `time` is multiplied by.

Most movements treat all cells of a piece alike, so that the shape stays easy to see.
"""

from collections.abc import Callable
from functools import lru_cache
from itertools import pairwise
from math import atan2, cos, exp, hypot, sin, sqrt, tau
from random import Random
from typing import NamedTuple

from ..shows._motif import ease
from ..shows.cosmati import cut
from .shapes import PANEL_ROWS, Part

HEIGHT = PANEL_ROWS * sqrt(3) / 2  # of the panel, where a cell is 1 wide
TO_CORNER = HEIGHT * 2 / 3  # from the middle of the panel
TO_EDGE = HEIGHT / 3
FROM_MIDDLE = 3  # a value for Options.direction


class Options(NamedTuple):
    """Choices that a movement can use to look different each time."""

    direction: int = 0  # 0 to 2 point at a corner, top first, and FROM_MIDDLE is outwards
    turn: int = 1  # 1 is clockwise, -1 is counterclockwise
    size: float = 1.0  # of the waves, about 0.6 to 1.6
    arms: int = 3  # 1 to 3
    seed: int = 0


type Movement = Callable[[Part, float, Options], float]


def along(part: Part, options: Options) -> float:
    """Tells how far a piece is in the direction of the movement, from 0 to 1."""
    if options.direction == FROM_MIDDLE:
        return hypot(part.x, part.y) / TO_CORNER
    angle = options.direction * tau / 3 - tau / 4
    return (part.x * cos(angle) + part.y * sin(angle) + TO_EDGE) / HEIGHT


def across(part: Part, options: Options) -> float:
    """Tells how far a piece is to the side of the movement, in cells. It is 0 in the middle."""
    angle = options.direction % 3 * tau / 3
    return part.x * cos(angle) + part.y * sin(angle)


def subdivide(part: Part, time: float, options: Options) -> float:
    """Cells light up in the order that a triangle is cut into smaller ones, and shimmer in that order too."""
    cycle = 9.0
    elapsed = (time - along(part, options) * 1.5 * options.size) % cycle
    level = cut(part.spot.rows, PANEL_ROWS)
    shimmer = 0.7 + 0.3 * cos(elapsed * 2.5 - level * 1.5)
    return ease((elapsed - level * 1.2) * 1.5) * ease(cycle - elapsed) * shimmer


def invert(part: Part, time: float, options: Options) -> float:
    """A wave switches each piece on, and the next wave switches it off."""
    half = 1.8
    elapsed = (time - along(part, options) * 2.5 * options.size) % (2 * half)
    return ease(elapsed * 2) if elapsed < half else 1 - ease((elapsed - half) * 2)


def endless_lap(part: Part, time: float, options: Options) -> float:
    """Lights with long tails go around the panel, and move in or out by a ring on each lap."""
    ring = min(part.spot.rows)
    if options.direction % 2:
        ring = 3 - ring  # outwards
    path = options.turn * part.spot.angle / tau % 1 + ring
    behind = (time * 0.4 - path) % (6 / (options.arms + 1))  # more arms are closer together
    return exp(-behind * 3 / options.size)


def bloom(part: Part, time: float, options: Options) -> float:
    """Pieces open from their middles, one after another, and close again."""
    cycle = 5.0
    age = (time - along(part, options) * 2.5 * options.size) % cycle
    return ease((age - part.reach * 0.5) * 1.5) * ease(cycle - 0.4 - age)


def polyrhythm(part: Part, time: float, options: Options) -> float:
    """Four groups strike 1, 2, 3 and 4 times a bar, and meet on the first beat."""
    bar = 4.0
    strikes = min(max(int(along(part, options) * 4), 0), 3) + 1
    since_strike = round(time * strikes / bar, 6) % 1 * bar / strikes
    return exp(-since_strike * 1.7)


def slither(part: Part, time: float, options: Options) -> float:
    """A bright body winds through the panel like a snake, with glints on its back."""
    distance = along(part, options) * PANEL_ROWS
    middle = 2.6 * sin(distance * 0.55 / options.size + time * 1.7) * options.turn
    body = min(max(1.25 - abs(across(part, options) - middle) / 3.2, 0.0), 1.0)
    glint = (0.5 + 0.5 * sin(distance * 1.1 + time * 4)) ** 6
    return body * (0.7 + 0.3 * glint)


def counter_scroll(part: Part, time: float, options: Options) -> float:
    """Neighboring bands slide in opposite directions."""
    band = int(along(part, options) * PANEL_ROWS / 2)
    way = 1 if band % 2 else -1
    return ease(0.5 + 0.9 * cos(across(part, options) * 1.3 / options.size + way * time * 1.8))


def hop(part: Part, time: float, options: Options) -> float:
    """Every third row of pieces is lit, and hops to the next one. After six hops, it hops towards another corner."""
    options = options._replace(direction=(options.direction + int(time * 1.2) // 6) % 3)
    row = int(along(part, options) * PANEL_ROWS / 2)
    hops, progress = divmod(time * 1.2, 1)
    landing = ease((progress - 0.5) * 2)
    lit = (row - int(hops)) % 3 == 0
    lit_next = (row - int(hops) - 1) % 3 == 0
    return lit * (1 - landing) + lit_next * landing


def whirl(part: Part, time: float, options: Options) -> float:
    """Curved arms turn around the middle of the panel."""
    angle = atan2(part.y, part.x) * options.arms - hypot(part.x, part.y) * 1.1 / options.size * options.turn
    return ease(0.5 + 0.8 * cos(angle - time * 1.5 * options.turn))


# Every cell and frame of a run needs the same rows. Designs are drawn one at a time, so a few runs are enough.
@lru_cache(maxsize=8)
def _rule_90(seed: int, run: int) -> list[list[bool]]:
    """Works out rows in which a cell is lit when exactly one of the two above it is."""
    random = Random(f'{seed} {run}')
    rows = [[True]]
    while len(rows) < PANEL_ROWS:
        # The row above is one cell too short on each side. Lighting those at random makes each run different.
        above = [random.random() < 0.3, *rows[-1], random.random() < 0.3]
        rows.append([a != b for a, b in pairwise(above)])
    return rows


def grow_by_rule(part: Part, time: float, options: Options) -> float:
    """A pattern grows down from the top by a rule (Rule 90), each time a different one, and then clears."""
    run, progress = divmod(time, 4.5)
    corner = options.direction % 3
    rows = part.spot.rows[corner:] + part.spot.rows[:corner]  # turns the panel, to grow from another corner
    row = PANEL_ROWS - 1 - rows[0]
    lit = _rule_90(options.seed, int(run))[row][min(rows[1], row)]
    drawn = ease((progress * 5 - row) * 0.8) * ease(((progress - 2.4) * -5 + row) * 0.8 + 1)
    return lit * drawn * (1.0 if part.spot.is_up else 0.4)


def ripple(part: Part, time: float, options: Options) -> float:
    """Smooth waves pass over the pieces."""
    return ease(0.5 + 0.7 * sin(time * 1.6 - along(part, options) * tau * 1.3 / options.size))


def pass_around(part: Part, time: float, options: Options) -> float:
    """A light goes around inside each piece, a little later in pieces that are farther along."""
    laps = time * 0.4 - along(part, options) * 0.8 - part.turn * options.turn
    return exp(-(laps % 1) * 2.5)


MOVEMENTS: dict[str, Movement] = {
    movement.__name__: movement
    for movement in (
        subdivide,
        invert,
        endless_lap,
        bloom,
        polyrhythm,
        slither,
        counter_scroll,
        hop,
        whirl,
        grow_by_rule,
        ripple,
        pass_around,
    )
}
