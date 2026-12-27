"""
Knobs are the settings of a show that people can change from the web page while it runs.

The name of this file starts with an underscore so that it isn't loaded as a show.
"""

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from logging import getLogger
from typing import Any

from ..color import hsv_from_json
from ..model import DisplayColor

logger = getLogger(__name__)

type Number = int | float
type KnobValue = Number | DisplayColor
# How a value is sent to the web page and saved in the playlist. A color is an {h, s, v} object.
type JSONValue = Number | dict[str, float]


@dataclass(frozen=True)
class ValueKnob:
    """
    Configurable knob for an int or float value.
    """

    default: Number
    min: Number
    max: Number
    step: Number

    def check(self, value: KnobValue) -> Number:
        """
        Limits a value to [min, max], and to a whole number if the knob moves in whole steps.

        Values can come from outside the web page. One out of range could crash or hang a show.
        """
        if not isinstance(value, (int, float)):
            raise TypeError(f'{value!r} is not a number')
        value = min(max(value, self.min), self.max)
        return round(value) if isinstance(self.step, int) else value

    def from_json(self, value: JSONValue) -> Number:
        return self.check(value)

    def to_json(self) -> dict[str, JSONValue]:
        return {'default': self.default, 'min': self.min, 'max': self.max, 'step': self.step}


@dataclass(frozen=True)
class HSVKnob:
    """
    Configurable knob for an HSV value.
    """

    default: DisplayColor

    def check(self, value: KnobValue) -> DisplayColor:
        if not isinstance(value, DisplayColor):
            raise TypeError(f'{value!r} is not a color')
        return value

    def from_json(self, value: JSONValue) -> DisplayColor:
        if not isinstance(value, dict):
            raise TypeError(f'{value!r} is not an object with h, s and v')
        return hsv_from_json(value)

    def to_json(self) -> dict[str, JSONValue]:
        return {'default': _value_to_json(self.default)}


type Knob = ValueKnob | HSVKnob


class Knobs(Mapping[str, KnobValue]):
    """
    The knobs of one show, at `show.knobs`. It maps the name of each knob to its current value.

    self.knobs.register('Chaos', ValueKnob(...))  # Add a knob
    self.knobs['Chaos']                           # Get its current value
    self.knobs['Chaos'] = 11                      # Set its value, which can be an int, float or color
    self.knobs.controls['Chaos'].max              # Get the knob itself

    Only use it from the thread that runs the show. The web page's changes reach that thread as commands.
    """

    def __init__(self):
        self.controls: dict[str, Knob] = {}
        self._current: dict[str, KnobValue] = {}
        # What the web page shows for each knob. It is JSON from the start, because shows may change a color that they
        # got from here, and that isn't what the person chose.
        self._json: dict[str, dict[str, Any]] = {}

    def register(self, name: str, knob: Knob):
        """
        Register a knob. Each show automatically has a Knobs as `self.knobs`.

        In a show, you might register a knob with:

        self.knobs.register('Base Color', HSVKnob(default=HSV(351.0/360.0, 1.0, 1.0)))

        or

        self.knobs.register('Low Saturation', ValueKnob(default=0.8, min=0.0, max=1.0, step=0.05))
        """
        if not name:
            raise ValueError('Cannot register knob with empty name')
        if name in self.controls:
            raise ValueError(f"Knob with name '{name}' already registered")

        self.controls[name] = knob
        self._current[name] = knob.default
        self._json[name] = {'name': name, 'value': knob.to_json(), 'type': type(knob).__name__}

    def __getitem__(self, name: str) -> KnobValue:
        return self._current[name]

    def __setitem__(self, name: str, value: KnobValue):
        """Sets a knob's value. Raises TypeError if the knob doesn't take that type. An unknown name is ignored."""
        if name not in self.controls:
            logger.warning(f"no knob is named '{name}'")
            return
        value = self.controls[name].check(value)
        self._current[name] = value
        self._json[name]['setting'] = _value_to_json(value)

    def __len__(self) -> int:
        return len(self.controls)

    def __iter__(self) -> Iterator[str]:
        return iter(self.controls)

    def apply_settings(self, settings: Mapping[str, JSONValue]):
        """
        Sets knobs from the settings saved on a playlist entry, where colors are {h, s, v} objects.

        A setting that doesn't fit a knob is logged and skipped, so that a bad one can't stop the show.
        """
        for name, value in settings.items():
            if name not in self.controls:
                logger.warning(f"skipping setting '{name}': no knob has that name")
                continue
            try:
                self[name] = self.controls[name].from_json(value)
            except (TypeError, ValueError) as e:
                logger.warning(f"skipping setting '{name}': {e}")

    @property
    def json_array(self) -> list[dict[str, Any]]:
        """
        Creates a JSON array of configured knobs, their default values, and the values they were set to, if any.

        For example:

        [{
          name: 'Color',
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
        return [dict(knob) for knob in self._json.values()]


def _value_to_json(value: KnobValue) -> JSONValue:
    """The JSON encoder doesn't know how to serialize a color, so this makes it an {h, s, v} object."""
    if isinstance(value, DisplayColor):
        h, s, v = value.hsv
        return {'h': h, 's': s, 'v': v}
    return value
