"""
What the web server and the ShowRunner tell each other. They run in different threads, and share nothing else but the
playlist.

Web puts commands on one queue, and the ShowRunner puts its status on another. Messages are frozen, so any thread can
read them safely.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .knobs import KnobValue


@dataclass(frozen=True)
class Status:
    """Represents current status of ShowRunner"""

    show: str
    show_start_time: float  # by time.perf_counter()
    max_show_time: int
    brightness_scale: float
    speed_scale: float
    knobs: Sequence[Mapping[str, Any]]  # see Knobs.json_array
    seconds_remaining: int = 0  # filled in when the web page asks for it


@dataclass(frozen=True)
class ClearCmd:
    """Clears panels and waits a couple seconds."""


@dataclass(frozen=True)
class StopCmd:
    """Stops the ShowRunner."""


@dataclass(frozen=True)
class RunShowCmd:
    """Run this show now, or this playlist entry, or the next show if neither is given."""

    show: str | None = None
    entry_id: int | None = None


@dataclass(frozen=True)
class RuntimeCmd:
    """Change show running time."""

    runtime: int


@dataclass(frozen=True)
class BrightnessCmd:
    """Change brightness scale in [0, 1]."""

    brightness: float


@dataclass(frozen=True)
class ShowKnobCmd:
    """Change a knob of this show, if it is still running."""

    show: str
    name: str
    value: KnobValue


@dataclass(frozen=True)
class SpeedCmd:
    """Change speed scale in [0.5, 2.0]. Higher is faster."""

    speed: float


type Command = ClearCmd | StopCmd | RunShowCmd | RuntimeCmd | BrightnessCmd | ShowKnobCmd | SpeedCmd
