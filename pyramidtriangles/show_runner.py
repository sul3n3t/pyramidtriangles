"""
ShowRunner is the primary thread. It maintains a status of what show(s) is running, when to change
shows, and display frames. The show runner can also modulate overall brightness and speed.
"""

import sqlite3
import time
from collections import deque
from collections.abc import Generator, Iterable, Mapping
from dataclasses import dataclass
from logging import getLogger
from queue import Empty, Queue
from threading import Event, Thread
from typing import Any

from .grid import Pyramid
from .playlist import Playlist
from .shows import KnobValue, Show, load_shows, random_shows

logger = getLogger(__name__)

# Pause before starting another show after a failure, so a broken show can't spin the loop.
FAILURE_PAUSE = 1.0  # seconds

# Shortest pause after a frame, for a show that can't keep up. It gives the sender and the web page a turn to run.
MIN_PAUSE = 0.005  # seconds


class ShowRunner(Thread):
    def __init__(
        self,
        pyramid: Pyramid,
        command_queue: Queue,
        status_queue: Queue,
        shutdown: Event,
        max_showtime: int,
        first_shows: Iterable[str] = (),
    ):
        # Set thread name
        super().__init__(name=type(self).__name__)

        self.pyramid = pyramid
        self.command_queue = command_queue
        self.status_queue = status_queue
        self.shutdown = shutdown
        self.__max_show_time = max_showtime

        # default settings
        self.__brightness_scale = 1.0
        self.__speed_scale = 1.0
        self.show_start_time = 0.0
        # when the current frame was due, by time.perf_counter()
        self.frame_due = 0.0

        # map of names -> show constructors
        self.shows = dict(load_shows())
        self.random_show_sequence = random_shows()
        # names of shows to play once, before the playlist
        self.first_shows = deque(first_shows)
        self.playlist = Playlist()

        # show state variables
        self.show: Show | None = None
        self.framegen: Generator[float] = (_ for _ in ())

    def _send_status(self):
        """
        Enqueue a status update in queue for consumers.
        """
        status = self.status
        if status:
            self.status_queue.put(status)

    @property
    def status(self):
        """
        Returns the status of the ShowRunner.
        """
        if self.show is None:
            return None

        knobs_json = []
        if self.show.knobs:
            knobs_json = self.show.knobs.json_array

        # Represents JSON status object
        return Status(
            show=self.show.name,
            show_start_time=self.show_start_time,
            knobs=knobs_json,
            max_show_time=self.max_show_time,
            brightness_scale=self.brightness_scale,
            speed_scale=self.speed_scale,
        )

    def process_command_queue(self):
        msgs = []
        while True:
            try:
                msgs.append(self.command_queue.get_nowait())
            except Empty:
                break
        for cmd in msgs:
            self._try_command(cmd)

    def _try_command(self, cmd):
        try:
            self._process_command(cmd)
        except Exception:
            # A bad command shouldn't interrupt the running show, or drop the commands after it.
            logger.exception('failed to process command: %s', cmd)

    def _process_command(self, msg):
        match msg:
            case ClearCmd():
                self.clear()
                self.shutdown.wait(2.0)
                self.frame_due = time.perf_counter()  # the show isn't behind, so its next frame gets its full time
            case RunShowCmd(show, entry_id):
                self.next_show(show, entry_id)
            case RuntimeCmd(runtime):
                self.max_show_time = runtime
            case BrightnessCmd(brightness):
                self.brightness_scale = brightness
            case SpeedCmd(speed):
                self.speed_scale = speed
            case ShowKnobCmd(show, name, value):
                curr_show_name = self.show.name if self.show else ''
                if curr_show_name != show:
                    logger.info('Received knob value for show %s but show %s running', show, curr_show_name)
                    return
                if self.show.knobs:
                    self.show.knobs[name] = value
                    self._send_status()  # so that the web page shows the new value
            case StopCmd():
                self.shutdown.set()
            case _:
                logger.warning('ignoring unknown msg: %s', msg)

    def clear(self):
        """Clears all panels."""
        self.pyramid.clear()

    def next_show(self, name: str | None = None, entry_id: int | None = None):
        """
        Sets the next show to run, in priority of:
            1. Show passed as `name` argument
            2. Playlist entry passed as `entry_id` argument
            3. Next of the shows to play first
            4. Next show in playlist
            5. Show from semi-random sequence generator

        If the entry `entry_id` was deleted, the running show carries on.

        A show from the playlist starts with the settings saved on its entry.
        """
        settings = {}
        show_cls: type[Show] | None = None
        if name is None and entry_id is None and self.first_shows:
            name = self.first_shows.popleft()
        if name:
            if name in self.shows:
                show_cls = self.shows[name]
            else:
                logger.warning('unknown show as argument: %s', name)

        if not show_cls:
            entry = None
            try:
                entry = self.playlist.next() if entry_id is None else self.playlist.play(entry_id)
            except sqlite3.DatabaseError as e:
                logger.error('error getting next show from playlist, skipping: %s', e)

            if entry is None and entry_id is not None and self.show:
                logger.warning('playlist entry %s is gone, keeping the current show', entry_id)
                return

            if entry:
                name = entry.show
                if name in self.shows:
                    show_cls = self.shows[name]
                    settings = entry.settings
                else:
                    logger.warning('unknown show from playlist: %s', name)

        if not show_cls:
            logger.info('choosing random show')
            (name, show_cls) = next(self.random_show_sequence)

        self.clear()

        logger.info('next show: %s', name)
        self.show = show_cls(self.pyramid)
        self.show.knobs.apply_settings(settings)
        self.show_start_time = time.perf_counter()
        self.frame_due = self.show_start_time
        self.framegen = self.show.next_frame()
        self._send_status()

    def get_next_frame(self):
        """return a delay or None"""
        try:
            return next(self.framegen)
        except StopIteration:
            return None

    def stop(self):
        """Stops the thread, even while it waits for the next frame. Can be called from any thread."""
        self.shutdown.set()
        self.command_queue.put(StopCmd())  # wakes the thread

    def _wait(self, seconds: float) -> bool:
        """
        Waits, but handles commands as they arrive. A long wait would otherwise make the web page seem stuck.

        Returns early if the thread is stopped or a command starts a show. Returns whether a command started a show.
        """
        show = self.show
        end = time.perf_counter() + seconds
        while not self.shutdown.is_set() and (remaining := end - time.perf_counter()) > 0:
            try:
                cmd = self.command_queue.get(timeout=remaining)
            except Empty:
                break
            self._try_command(cmd)
            if self.show is not show:
                return True
        return False

    def _pause(self, delay: float):
        """
        Waits until the next frame is due, `delay` seconds after this frame was due.

        Drawing time is part of the delay, so it doesn't slow the show down. A show that falls behind carries on from
        there, and doesn't rush to catch up.
        """
        now = time.perf_counter()
        self.frame_due = max(self.frame_due + delay, now + min(delay, MIN_PAUSE))
        self._wait(self.frame_due - now)

    def _recover(self):
        """
        Starts another show after a failure, retrying until one starts or shutdown is triggered.

        Commands are still handled in between, so that a working show can be picked from the web page.
        """
        while not self.shutdown.is_set():
            if self._wait(FAILURE_PAUSE) or self.shutdown.is_set():
                return
            try:
                self.next_show()
                return
            except Exception:
                logger.exception('failed to start next show')

    def run(self):
        if not self.show:
            try:
                self.next_show()
            except Exception:
                logger.exception('failed to start first show')
                self._recover()

        # Loops until the shutdown event is triggered
        while not self.shutdown.is_set():
            try:
                self.process_command_queue()

                delay = self.get_next_frame()
                self.pyramid.go()
                if delay:
                    self._pause(delay / self.speed_scale)

                    now = time.perf_counter()
                    elapsed = now - self.show_start_time
                    if elapsed > self.max_show_time:
                        logger.info('max show time elapsed, changing shows')
                        self.next_show()
                else:
                    logger.info('show is out of frames, waiting...')
                    if not self._wait(2) and not self.shutdown.is_set():
                        self.next_show()
            except Exception:
                name = self.show.name if self.show else None
                logger.exception('unexpected exception in show loop while running %s', name)
                self._recover()

    @property
    def max_show_time(self) -> int:
        return self.__max_show_time

    @max_show_time.setter
    def max_show_time(self, show_time: int):
        """Sets show_time, at least 5 seconds."""
        self.__max_show_time = max(5, show_time)
        self._send_status()

    @property
    def brightness_scale(self) -> float:
        return self.__brightness_scale

    @brightness_scale.setter
    def brightness_scale(self, brightness: float):
        """Sets brightness in [0, 1]."""
        self.__brightness_scale = min(max(0.0, brightness), 1.0)
        self.pyramid.face.model.brightness = self.__brightness_scale
        self._send_status()

    @property
    def speed_scale(self) -> float:
        return self.__speed_scale

    @speed_scale.setter
    def speed_scale(self, speed: float):
        """Sets show speed multiplier in [0.5, 2.0], 1.0 is normal, lower is slower, higher is faster."""
        self.__speed_scale = min(max(0.5, speed), 2.0)
        self._send_status()


@dataclass
class Status:
    """Represents current status of ShowRunner"""

    show: str
    show_start_time: float
    max_show_time: int
    brightness_scale: float
    speed_scale: float
    # {show: [{knob1: {_some values_}}, ...]}
    knobs: Iterable[Mapping[str, Mapping[str, Any]]]
    seconds_remaining: int = 0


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
    show: str
    name: str
    value: KnobValue


@dataclass(frozen=True)
class SpeedCmd:
    speed: float
