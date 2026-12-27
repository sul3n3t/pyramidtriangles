"""
Puts numbers on how a pattern moves and looks, and on how alike two patterns are.

The numbers can't tell if a pattern is good. They catch what still pictures hide, such as flicker, and they rule out
patterns that are plainly too fast, too slow or too empty before the critic looks at the rest.
"""

from collections.abc import Callable, Iterable
from functools import cache
from itertools import permutations
from math import ceil
from typing import NamedTuple

import numpy as np

from ..grid import Cell, Pyramid
from ..model.null import NullModel
from ..preview import Frame, play
from ..shows import Show
from ..shows._motif import spots

SECONDS = 24.0  # enough for a design to reach its third phrase
SAMPLES_PER_SECOND = 30  # as often as frames are sent to the lights
VISIBLE = 0.04  # a change in color that can be seen, where black to white is 1

LUMINANCE = np.array([0.2126, 0.7152, 0.0722])  # how bright red, green and blue look

type Film = np.ndarray  # colors from 0 to 1, by sample, cell and channel


@cache  # The panel never changes, and every pattern is measured on it.
def panel() -> tuple[list[Cell], np.ndarray]:
    """Returns the cells of a panel from top to bottom, and the pairs of cells that share a side."""
    cells = sorted(Pyramid.build_single(NullModel()).panel.cells, key=lambda cell: cell.position)
    index = {cell.position: i for i, cell in enumerate(cells)}
    pairs = []
    for i, cell in enumerate(cells):
        neighbors = [cell.right]
        if cell.is_up:
            neighbors.append(cell.below)  # only up cells have a side at the bottom
        pairs += [(i, index[neighbor]) for neighbor in neighbors if neighbor is not None]
    return cells, np.array(pairs)


def film(frames: Iterable[Frame]) -> Film:
    """Samples frames at a steady rate, so that shows with different delays can be compared."""
    cells, _ = panel()
    frames = list(frames)
    pictures = np.array([[frame.colors[cell] for cell in cells] for frame in frames]) / 255
    ends = np.cumsum([frame.delay for frame in frames])
    times = np.arange(ceil(ends[-1] * SAMPLES_PER_SECOND - 1e-6)) / SAMPLES_PER_SECOND
    return pictures[np.searchsorted(ends - 1e-6, times, side='right').clip(max=len(frames) - 1)]


def record(new_show: Callable[[Pyramid], Show], seconds: float = SECONDS) -> Film:
    """Runs a show and samples it."""
    return film(play(new_show, seconds))[: round(seconds * SAMPLES_PER_SECOND)]


class Measurements(NamedTuple):
    speed: float  # how much the colors change each second, on average over the panel
    moving: float  # part of the cells that visibly change in half a second
    flicker: float  # times a second that the busiest quarter of the cells turn clearly brighter and darker again
    pictures: float  # visibly different pictures for each second
    repeats: float  # seconds until the pattern starts again, or 0 if it doesn't in the first 16 seconds
    brightness: float  # average, where 1 is all white
    contrast: float  # between the brightest and darkest tenths of the panel
    hues: int  # clearly different hues, out of 12
    region: float  # cells in an average patch of one color

    def problems(self) -> list[str]:
        """Lists reasons not to show the pattern to the critic. Empty if there are none."""
        found = []
        for name, (low, high) in LIMITS.items():
            value = getattr(self, name)
            if value < low:
                found.append(f'{name} {value:.2f} is under {low}')
            if value > high:
                found.append(f'{name} {value:.2f} is over {high}')
        if 0 < self.repeats < SHORTEST_LOOP:
            found.append(f'repeats every {self.repeats:.1f} seconds')
        return found


# Set from shows that Justin has judged. The ten that he picked are inside all of these, with some room. Flying Geese
# had "too few unique frames" at 5.3 pictures a second, and Three Scales lacked movement at 4.3.
LIMITS = {
    'speed': (0.06, 0.6),
    'moving': (0.12, 0.9),
    'flicker': (0.0, 1.0),
    'pictures': (5.5, SAMPLES_PER_SECOND),
    'brightness': (0.08, 0.7),
    'contrast': (0.3, 1.0),
}
SHORTEST_LOOP = 2.0  # seconds


def _flicker(light: np.ndarray, swing: float = 0.15) -> float:
    """Counts how often each cell goes up and down again in brightness by at least `swing`."""
    seconds = len(light) / SAMPLES_PER_SECOND
    turns = np.zeros(light.shape[1])
    rising = np.zeros(light.shape[1], dtype=int)  # 1 or -1 after the first swing
    extreme = light[0].copy()  # the last high or low point of each cell
    for now in light[1:]:
        extreme = np.where(
            rising == 1, np.maximum(extreme, now), np.where(rising == -1, np.minimum(extreme, now), extreme)
        )
        turned = (np.abs(now - extreme) >= swing) & (np.sign(now - extreme) != rising)
        rising = np.where(turned, np.sign(now - extreme).astype(int), rising)
        extreme = np.where(turned, now, extreme)
        turns += turned
    busiest = np.sort(turns)[-(len(turns) // 4) :]
    return float(busiest.mean() / 2 / seconds)  # up and down again are two turns


def _repeats(film: Film) -> float:
    """Finds the shortest time after which the pattern looks nearly the same again, up to two thirds of the film."""
    moving = np.abs(film - film.mean(axis=0)).mean()
    for shift in range(SAMPLES_PER_SECOND // 2, len(film) * 2 // 3):
        # Comparing every fourth sample is enough, but the shift itself has to be exact.
        if np.abs(film[shift::4] - film[:-shift:4]).mean() < 0.15 * moving:
            return shift / SAMPLES_PER_SECOND
    return 0.0


def _regions(picture: np.ndarray) -> float:
    """Average size of the patches of similar color, counting each cell once, so that large ones weigh more."""
    _, pairs = panel()
    alike = np.abs(picture[pairs[:, 0]] - picture[pairs[:, 1]]).max(axis=1) < 2 * VISIBLE
    patch = np.arange(len(picture))
    # Joining neighbors gives each patch the lowest number in it, after enough rounds to cross the patch.
    while True:
        before = patch.copy()
        for a, b in pairs[alike]:
            patch[a] = patch[b] = min(patch[a], patch[b])
        if (patch == before).all():
            break
    sizes = np.bincount(patch)
    return float(sizes[patch].mean())


def hue_weights(colors: np.ndarray) -> np.ndarray:
    """Adds up the light in each twelfth of the color wheel, starting at red. Grays and dim colors don't count."""
    high, low = colors.max(axis=1), colors.min(axis=1)
    vivid = high - low > 0.15
    red, green, blue = colors[vivid].T
    high, chroma = high[vivid], (high - low)[vivid]
    # The hue is a number from 0 to 6: which channel is the highest, and which way the other two lean.
    hue = np.select(
        [high == red, high == green],
        [(green - blue) / chroma % 6, (blue - red) / chroma + 2],
        (red - green) / chroma + 4,
    )
    return np.bincount((hue * 2).round().astype(int) % 12, weights=chroma, minlength=12)


def _hues(film: Film) -> int:
    """Counts the twelfths of the color wheel that have at least 3% of the light."""
    weights = hue_weights(film[::15].reshape(-1, 3))
    return int((weights > 0.03 * weights.sum()).sum())


def measure(film: Film) -> Measurements:
    seconds = len(film) / SAMPLES_PER_SECOND
    light = film @ LUMINANCE
    half = SAMPLES_PER_SECOND // 2
    steps = np.abs(np.diff(film, axis=0)).mean(axis=2)

    # A picture counts as new when a few cells have visibly changed since the last one that counted.
    pictures, last = 1, film[0]
    for now in film[1:]:
        if (np.abs(now - last).max(axis=1) > 2 * VISIBLE).sum() >= 3:
            pictures += 1
            last = now

    order = np.sort(light, axis=1)
    tenth = light.shape[1] // 10
    return Measurements(
        speed=float(steps.sum() / seconds / film.shape[1]),
        moving=float((np.abs(film[half:] - film[:-half]).max(axis=2) > VISIBLE).mean()),
        flicker=_flicker(light),
        pictures=pictures / seconds,
        repeats=_repeats(film),
        brightness=float(light.mean()),
        contrast=float((order[:, -tenth:].mean(axis=1) - order[:, :tenth].mean(axis=1)).mean()),
        hues=_hues(film),
        region=float(np.mean([_regions(picture) for picture in film[::30]])),
    )


class Signature(NamedTuple):
    """What to compare two patterns by. It doesn't depend on when a pattern starts."""

    edges: np.ndarray  # how different each cell is from each neighbor, which outlines the shape
    together: np.ndarray  # for each pair of cells, how much they get brighter and darker together
    following: np.ndarray  # the same, but the second cell half a second later, which shows the direction
    colors: np.ndarray  # part of the light in each hue, and in white


@cache  # for the same reason as `panel`
def _symmetries() -> list[np.ndarray]:
    """The six ways to turn and mirror a panel onto itself, as the cell that comes in place of each cell."""
    cells, _ = panel()
    rows = {spot.cell.position: spot.rows for spot in spots(Pyramid.build_single(NullModel()).panel)}
    places = [rows[cell.position] for cell in cells]
    index = {place: i for i, place in enumerate(places)}
    return [np.array([index[tuple(place[i] for i in turned)] for place in places]) for turned in permutations(range(3))]


def signature(film: Film) -> Signature:
    cells, pairs = panel()
    edges = np.zeros((len(cells), len(cells)))
    difference = np.abs(film[:, pairs[:, 0]] - film[:, pairs[:, 1]]).max(axis=2).mean(axis=0)
    edges[pairs[:, 0], pairs[:, 1]] = edges[pairs[:, 1], pairs[:, 0]] = difference

    light = film @ LUMINANCE
    light = light - light.mean(axis=0)
    spread = np.sqrt((light**2).sum(axis=0))
    light /= np.where(spread > 1e-6, spread, np.inf)  # a cell that never changes goes with no other cell

    pixels = film[::15].reshape(-1, 3)
    weights = np.append(hue_weights(pixels), pixels.min(axis=1).sum())
    half = SAMPLES_PER_SECOND // 2
    return Signature(edges, light.T @ light, light[:-half].T @ light[half:], weights / max(weights.sum(), 1e-6))


def _difference(a: np.ndarray, b: np.ndarray) -> float:
    """Compares two tables of numbers. Returns 0 if they are equal, and 1 if they have nothing in common."""
    return np.abs(a - b).sum() / max(np.abs(a).sum() + np.abs(b).sum(), 1e-6)


def distance(a: Signature, b: Signature) -> float:
    """
    Tells how different two patterns are: 0 is the same, and 1 has nothing in common.

    Patterns that are the same after turning or mirroring the panel count as the same. Colors count for little, because
    they are easy to change.
    """
    colors = np.abs(a.colors - b.colors).sum() / 2
    size = np.linalg.norm(a.edges) * np.linalg.norm(b.edges)
    best = 1.0
    for turned in _symmetries():
        rows, columns = np.ix_(turned, turned)
        shape = 1 - (a.edges * b.edges[rows, columns]).sum() / max(size, 1e-6)
        movement = (
            _difference(a.together, b.together[rows, columns]) + _difference(a.following, b.following[rows, columns])
        ) / 2
        best = min(best, 0.4 * shape + 0.4 * movement + 0.2 * colors)
    return float(best)
