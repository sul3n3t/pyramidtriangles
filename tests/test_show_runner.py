from queue import Queue
from threading import Event
import time

import pytest

from pyramidtriangles import show_runner
from pyramidtriangles.show_runner import (
    BrightnessCmd, ClearCmd, RunShowCmd, RuntimeCmd, ShowKnobCmd, ShowRunner, SpeedCmd, speed_interpolation
)
from pyramidtriangles.shows import Show, ValueKnob


class Good(Show, disable=True):
    """Runs forever."""
    def __init__(self, pyramid):
        self.knobs.register('Size', ValueKnob(default=1, min=0, max=5, step=1))

    def next_frame(self):
        while True:
            yield 0.001


class Other(Good, disable=True):
    pass


class Short(Good, disable=True):
    """Runs out of frames right away."""
    def next_frame(self):
        yield 0.001


class CrashesInFrame(Good, disable=True):
    def next_frame(self):
        yield 0.001
        raise RuntimeError('crash in next_frame()')


class CrashesInInit(Show, disable=True):
    def __init__(self, pyramid):
        raise RuntimeError('crash in __init__()')

    def next_frame(self):
        yield 0.001


@pytest.fixture
def runner(pyramid, playlist, monkeypatch):
    monkeypatch.setattr(show_runner, 'FAILURE_PAUSE', 0.001)
    r = ShowRunner(pyramid=pyramid, command_queue=Queue(), status_queue=Queue(), shutdown=Event(), max_showtime=60)
    r.shows = {cls.__name__: cls for cls in (Good, Other, Short, CrashesInFrame, CrashesInInit)}
    r.random_show_sequence = iter(lambda: ('Good', Good), None)
    yield r
    r.shutdown.set()
    if r.is_alive():
        r.join(5)


def wait_for_show(runner, name):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if runner.show and runner.show.name == name:
            return
        time.sleep(0.005)
    pytest.fail(f'{name} never ran, alive={runner.is_alive()} show={runner.show}')


def send(runner, *cmds):
    for cmd in cmds:
        runner.command_queue.put(cmd)
    runner.process_command_queue()


def test_next_show_priority(runner, playlist):
    runner.next_show()
    assert runner.show.name == 'Good'  # random when the playlist is empty

    playlist.append('Other')
    playlist.append('Short')
    runner.next_show()
    assert runner.show.name == 'Other'
    runner.next_show('Good')
    assert runner.show.name == 'Good'
    runner.next_show()  # the playlist carries on from where it was
    assert runner.show.name == 'Short'


def test_unknown_show_falls_back(runner, playlist):
    runner.next_show('Missing')
    assert runner.show.name == 'Good'

    playlist.append('Missing')
    runner.next_show()
    assert runner.show.name == 'Good'


def test_commands(runner):
    send(runner, RunShowCmd('Other'), RuntimeCmd(30), BrightnessCmd(0.5), SpeedCmd(2.0))
    assert runner.show.name == 'Other'
    assert runner.max_show_time == 30
    assert runner.pyramid.face.model.brightness == runner.brightness_scale == 0.5
    assert runner.speed_scale == 2.0


def test_settings_are_clamped(runner):
    send(runner, RuntimeCmd(1), BrightnessCmd(9), SpeedCmd(9))
    assert (runner.max_show_time, runner.brightness_scale, runner.speed_scale) == (5, 1.0, 2.0)
    send(runner, BrightnessCmd(-1), SpeedCmd(0))
    assert (runner.brightness_scale, runner.speed_scale) == (0.0, 0.5)


def test_clear_command(runner):
    runner.shutdown.set()  # skips the pause after clearing
    runner.pyramid.clear(show_runner.util.choose_random_hsv())
    send(runner, ClearCmd())
    assert not runner.pyramid.face.model.lit_by_universe()


def test_knob_command_only_applies_to_running_show(runner):
    runner.next_show('Good')
    send(runner, ShowKnobCmd(show='Other', name='Size', value=3))
    assert runner.show.knobs['Size'] == 1
    send(runner, ShowKnobCmd(show='Good', name='Size', value=3))
    assert runner.show.knobs['Size'] == 3


def test_bad_command_does_not_interrupt(runner):
    runner.next_show('Good')
    show = runner.show
    send(runner, SpeedCmd('fast'), RunShowCmd('CrashesInInit'), object(), BrightnessCmd(0.25))
    assert runner.show is show
    assert next(runner.framegen)
    assert runner.brightness_scale == 0.25  # commands after the bad ones still apply


def test_status(runner):
    assert runner.status is None
    runner.next_show('Good')
    status = runner.status_queue.get_nowait()
    assert (status.show, status.max_show_time) == ('Good', 60)
    assert [knob['name'] for knob in status.knobs] == ['Size']


@pytest.mark.parametrize('broken', ['CrashesInFrame', 'CrashesInInit'])
def test_crashing_show_moves_to_next(runner, playlist, broken):
    playlist.append(broken)
    playlist.append('Other')
    runner.start()
    wait_for_show(runner, 'Other')
    assert runner.is_alive()


def test_only_broken_shows_keeps_thread_alive(runner, playlist):
    entry = playlist.append('CrashesInInit')
    runner.start()
    time.sleep(0.05)
    assert runner.is_alive()

    # and it recovers when a working show is available
    playlist.append('Other')
    playlist.delete(entry)
    wait_for_show(runner, 'Other')


def test_commands_work_while_every_show_fails(runner, playlist):
    playlist.append('CrashesInInit')
    runner.start()
    time.sleep(0.05)
    runner.command_queue.put(BrightnessCmd(0.5))
    runner.command_queue.put(RunShowCmd('Other'))
    wait_for_show(runner, 'Other')
    assert runner.brightness_scale == 0.5


def test_changes_show_after_max_time(runner, playlist):
    playlist.append('Good')
    playlist.append('Other')
    runner._ShowRunner__max_show_time = 0.02  # below the minimum that the setter allows
    runner.start()
    wait_for_show(runner, 'Good')
    wait_for_show(runner, 'Other')


def test_shutdown_stops_thread(runner):
    runner.start()
    wait_for_show(runner, 'Good')
    runner.shutdown.set()
    runner.join(5)
    assert not runner.is_alive()


@pytest.mark.parametrize('value, expected', [(0.0, 2.0), (0.25, 1.5), (0.5, 1.0), (1.0, 0.5)])
def test_speed_interpolation(value, expected):
    assert speed_interpolation(value) == pytest.approx(expected)
