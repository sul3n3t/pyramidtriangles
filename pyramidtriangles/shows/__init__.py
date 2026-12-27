"""
All shows are contained in this directory/package.

All shows should inherit from Show (below), which automatically registers
shows and provides some default functionality.
"""

import importlib
from abc import ABC, abstractmethod
from collections.abc import Generator, Iterator
from functools import cache, cached_property
from logging import getLogger
from pathlib import Path
from random import choice
from typing import cast

from ..grid import Pyramid
from ._knobs import HSVKnob, Knobs, KnobValue, ValueKnob

logger = getLogger(__name__)

# Will contain all available non-debug shows and debug shows, respectively.
registry = set()
debug_registry = set()


# This function, like the original version, dynamically imports all files in
# this directory so individual show files don't need to be imported.
@cache
def load_shows() -> list[tuple[str, type[Show]]]:
    """Return a sorted list of (name, class) tuples of all Show subclasses."""
    for name in Path(__file__).parent.glob('[!_]*.py'):
        try:
            importlib.import_module(f'pyramidtriangles.shows.{name.stem}')
        except ImportError as e:
            logger.warning(f'failed to import {name}: {e}')

    return sorted([(cls.__name__, cast(type[Show], cls)) for cls in registry])


def random_shows(no_repeat: float = 1 / 3) -> Iterator[tuple[str, type[Show]]]:
    """
    Returns an infinite sequence of randomized shows.

    It remembers the last `no_repeat` proportion of items to avoid replaying
    shows too soon. `no_repeat` defaults to 1/3 of the number of shows.

    Shows marked `debug=True` are not included in the sequence.
    """
    seq = load_shows()  # sequence of tuples of (name, class)
    seen = []

    while True:
        (name, cls) = choice(seq)
        if name not in seen and cls not in debug_registry:
            seen.append(name)
            if len(seen) >= no_repeat * len(seq):
                seen.pop(0)
            yield name, cls


class Show(ABC):
    """
    Abstract base class for all shows.

    By inheriting from Show (e.g. `class AwesomeShow(Show):` the show will be
    found and listed as a runnable show.

    Shows can be disabled with a flag: `class UnfinishedShow(Show, disable=True):`
    Shows can be marked debug with a flag: `class IndexDebug(Show, debug=True):`
    The flags can be combined.

    Shows MUST implement `next_frame()`.
    Shows MAY override `description()` to give context about what the show does.
    """

    # This is using the relatively new __init_subclass__() which is executed for
    # every subclass of Show before __init__(). Each subclass of Show gets added
    # to the module-level registry list.
    # This could have used Show.__subclasses__() to find all shows, but this
    # approach makes it easy and clear to label shows disabled or debug.
    @classmethod
    def __init_subclass__(cls, disable=False, debug=False, **kwargs):
        # https://blog.yuo.be/2018/08/16/__init_subclass__-a-simpler-way-to-implement-class-registries-in-python/
        super().__init_subclass__(**kwargs)
        if not disable:
            registry.add(cls)
        if debug:
            debug_registry.add(cls)

    @abstractmethod
    def __init__(self, pyramid: Pyramid): ...

    @property
    def name(self) -> str:
        """Returns the name of the show."""
        return type(self).__name__

    @staticmethod
    def description() -> str:
        """
        Returns a show's description when overridden, or empty string.
        """
        return ''

    @cached_property
    def knobs(self) -> Knobs:
        """
        The show's knobs. Created when first used, so that a show doesn't need to call `super().__init__()`.
        """
        return Knobs()

    # next_frame returns a generator of floats, so the function should `yield` float values.
    @abstractmethod
    def next_frame(self) -> Generator[float]:
        """
        Draw the next step of the animation.  This is the main loop of the show.  Set some pixels and then 'yield' a
        number to indicate how long you'd like to wait before drawing the next frame.  Delay numbers are in seconds.
        """
        ...
