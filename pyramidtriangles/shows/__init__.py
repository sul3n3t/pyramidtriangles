"""
All shows are contained in this directory/package.

All shows should inherit from Show (below), which automatically registers
shows and provides some default functionality.
"""

import importlib
import queue
from abc import ABC, abstractmethod
from collections.abc import Generator, Iterable, Iterator, Mapping, MutableMapping
from dataclasses import dataclass
from functools import cache
from logging import getLogger
from pathlib import Path
from random import choice
from typing import cast

from ..color import hsv_from_json
from ..grid import Pyramid
from ..model import DisplayColor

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

    @property
    def knobs(self) -> Knobs:
        """
        Returns the show's knobs. Creates a new one if needed.
        """
        try:
            return self.__knobs
        except AttributeError:
            self.__knobs = Knobs()
            return self.__knobs

    # next_frame returns a generator of floats, so the function should `yield` float values.
    @abstractmethod
    def next_frame(self) -> Generator[float]:
        """
        Draw the next step of the animation.  This is the main loop of the show.  Set some pixels and then 'yield' a
        number to indicate how long you'd like to wait before drawing the next frame.  Delay numbers are in seconds.
        """
        ...


type KnobType = ValueKnob | HSVKnob
type KnobValue = int | float | DisplayColor
type V = int | float


@dataclass
class ValueKnob:
    """
    Configurable knob for an int or float value.
    """

    default: V
    min: V
    max: V
    step: V

    def fit(self, value: V) -> V:
        """Limits a value to [min, max], and to a whole number if the knob moves in whole steps."""
        value = min(max(value, self.min), self.max)
        return round(value) if isinstance(self.step, int) else value


@dataclass
class HSVKnob:
    """
    Configurable knob for an HSV value.
    """

    default: DisplayColor


class Knobs(MutableMapping):
    """
    Mediates setting/getting of knob values to ensure thread safety. Each show
    will have its own Knobs at show.knobs.

    knobs = Knobs()             # Works like a dict
    knobs['Current speed']      # Get a knob's current value
    knobs['Chaos factor'] = 11  # Set a knob's value, can be int, float, color
    """

    def __init__(self):
        self.queue = queue.Queue()
        # Holds name -> default knob values
        self.knobs: dict[str, KnobType] = {}
        # Holds name -> current knob values, which gets updated
        self.values = {}
        # Holds name -> values that were set, as JSON. A separate copy, because shows may change a color in `values`.
        self.settings: dict[str, int | float | dict[str, float]] = {}

    def _process_queue(self):
        """
        Process queue of submitted knob values. Values updates are put in a
        queue for thread-safety.
        """
        while True:
            try:
                (name, value) = self.queue.get_nowait()
                if name not in self.values:
                    logger.warning(f"{type(self).__name__}: knob name '{name}' in queue but not registered")
                    continue  # skipping

                knob = self.knobs[name]
                if isinstance(knob, ValueKnob) and isinstance(value, (int, float)):
                    # Values can come from outside the web page. One out of range could crash or hang a show.
                    value = knob.fit(value)

                if isinstance(value, (int, float, DisplayColor)):
                    self.values[name] = value
                    self.settings[name] = _to_json(value)
                else:
                    raise TypeError(f'Unexpected knob value type {type(value)}')
            except queue.Empty:
                break

    def register(self, name: str, knob: KnobType):
        """
        Register a knob. Each show automatically has a Knobs as `self.knobs`.

        In a show, you might register a knob with:

        self.knobs.register('Base Color', HSVKnob(default=HSV(351.0/360.0, 1.0, 1.0)))

        or

        self.knobs.register('Low Saturation', ValueKnob(default=0.8, min=0.0, max=1.0, step=0.05))
        """
        if not name:
            raise ValueError('Cannot register knob with empty name')
        if name in self.knobs or name in self.values:
            raise ValueError(f"Knob with name '{name}' already registered")

        self.knobs[name] = knob
        self.values[name] = knob.default

    def __getitem__(self, name: str) -> KnobValue:
        """
        Allows getting a knob value in a show with `self.knobs['Knob name']`.
        """
        self._process_queue()
        return self.values[name]

    def __setitem__(self, name: str, value: KnobValue):
        """
        Allows setting a knob value in a show with `self.knobs['Knob name'] = value`.
        """
        # Values are going to be updated via web, which runs many threads.
        # All value updates are put in a queue for thread-safety.
        self.queue.put_nowait((name, value))

    def apply_settings(self, settings: Mapping[str, int | float | dict[str, float]]):
        """
        Sets knobs from the settings saved on a playlist entry, where colors are {h, s, v} objects.

        A setting that doesn't fit a knob is logged and skipped, so that a bad one can't stop the show.
        """
        for name, value in settings.items():
            knob = self.knobs.get(name)
            if isinstance(knob, HSVKnob) and isinstance(value, dict):
                try:
                    self[name] = hsv_from_json(value)
                except ValueError as e:
                    logger.warning("skipping setting '%s': %s", name, e)
            elif isinstance(knob, ValueKnob) and isinstance(value, (int, float)):
                self[name] = value
            else:
                logger.warning("skipping setting '%s': no knob accepts %s", name, value)

    def __delitem__(self, name: str):
        """Deletes a knob."""
        del self.knobs[name]
        del self.values[name]
        self.settings.pop(name, None)

    def __len__(self):
        """Enables len(knobs)"""
        return len(self.values)

    def __iter__(self):
        """Enables iterating over knobs"""
        return iter(self.values)

    @property
    def json_array(self) -> Iterable[Mapping[str, str | dict[str, float]]]:
        """
        Creates a JSON array of configured knobs, their default values, and the values they were set to, if any.

        For example:

        [{
          name: 'Speed',
          value: {
            default: {
              h: 1.0,
              s: 1.0,
              v: 1.0,
            },
          },
          type: 'HSVKnob',
          setting: {
            h: 0.5,
            s: 1.0,
            v: 1.0,
          },
        },
        ...]

        Actual JSON encoding is left to cherrypy as part of a larger message.
        """
        self._process_queue()
        ret = []
        for name, knob in self.knobs.items():
            knob_type = type(knob).__name__
            if isinstance(knob.default, DisplayColor):
                knob.default = _to_json(knob.default)
            item = {'name': name, 'value': knob, 'type': knob_type}
            if name in self.settings:
                item['setting'] = self.settings[name]
            ret.append(item)
        return ret


def _to_json(value: KnobValue) -> int | float | dict[str, float]:
    """The JSON encoder doesn't know how to serialize a color, so this makes it an {h, s, v} object."""
    if isinstance(value, DisplayColor):
        h, s, v = value.hsv
        return {'h': h, 's': s, 'v': v}
    return value
