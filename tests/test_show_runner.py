import time
from queue import Queue
from threading import Event

import pytest

from pyramidtriangles import show_runner
from pyramidtriangles.color import HSV
from pyramidtriangles.show_runner import (
    BrightnessCmd,
    ClearCmd,
    RunShowCmd,
    RuntimeCmd,
    ShowKnobCmd,
    ShowRunner,
    SpeedCmd,
    speed_interpolation,
)
from pyramidtriangles.shows import Show, ValueKnob
from pyramidtriangles.shows.warp import Warp

DEFAULT_SIZE = 1
SAVED_SIZE = 3
OTHER_SAVED_SIZE = 5
FRAME_DELAY = 0.001  # seconds


class Good(Show, disable=True):
    """Runs forever."""

    def __init__(self, pyramid):
        self.knobs.register('Size', ValueKnob(default=DEFAULT_SIZE, min=0, max=5, step=1))

    def next_frame(self):
        while True:
            yield FRAME_DELAY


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


def add_entry(playlist, show, settings):
    entry_id = playlist.append(show)
    playlist.update_settings(entry_id, settings)
    return entry_id


def test_each_playlist_entry_keeps_its_own_settings(runner, playlist):
    add_entry(playlist, 'Good', {'Size': SAVED_SIZE})
    add_entry(playlist, 'Good', {'Size': OTHER_SAVED_SIZE})
    playlist.append('Good')

    sizes = []
    for _ in playlist.current_playlist():
        runner.next_show()
        sizes.append(runner.show.knobs['Size'])
    assert sizes == [SAVED_SIZE, OTHER_SAVED_SIZE, DEFAULT_SIZE]


def test_settings_apply_to_entry_picked_on_web_page(runner, playlist):
    add_entry(playlist, 'Good', {'Size': SAVED_SIZE})
    picked = add_entry(playlist, 'Good', {'Size': OTHER_SAVED_SIZE})
    send(runner, RunShowCmd(entry_id=picked))
    assert runner.show.knobs['Size'] == OTHER_SAVED_SIZE


def test_double_click_plays_the_picked_entry(runner, playlist):
    playlist.append('Good')
    picked = playlist.append('Other')
    playlist.append('Short')
    send(runner, RunShowCmd(entry_id=picked), RunShowCmd(entry_id=picked))
    assert (runner.show.name, playlist.current_entry()) == ('Other', picked)


def test_picking_an_entry_as_the_show_changes(runner, playlist):
    playlist.append('Good')
    picked = playlist.append('Other')
    playlist.append('Short')
    runner.command_queue.put(RunShowCmd(entry_id=picked))
    runner.next_show()  # the show's time ran out before the command was handled
    runner.process_command_queue()
    assert (runner.show.name, playlist.current_entry()) == ('Other', picked)


def test_picking_a_deleted_entry_keeps_the_show(runner, playlist):
    deleted = playlist.append('Other')
    playlist.delete(deleted)
    runner.next_show('Good')
    show = runner.show
    send(runner, RunShowCmd(entry_id=deleted))
    assert runner.show is show


def test_playlist_settings_need_the_playlist(runner, playlist):
    add_entry(playlist, 'Good', {'Size': SAVED_SIZE})
    runner.next_show('Good')  # picked by name
    assert runner.show.knobs['Size'] == DEFAULT_SIZE

    # an entry for a show that doesn't exist, which is replaced by a random one
    playlist.clear()
    add_entry(playlist, 'Missing', {'Size': SAVED_SIZE})
    runner.next_show()
    assert (runner.show.name, runner.show.knobs['Size']) == ('Good', DEFAULT_SIZE)


def test_saved_color_reaches_the_panels(runner, playlist):
    runner.shows['Warp'] = Warp
    green = HSV(120, 1.0, 1.0)
    h, s, v = green.hsv
    add_entry(playlist, 'Warp', {'Base Color': {'h': h, 's': s, 'v': v}})
    runner.next_show()
    next(runner.framegen)

    model = runner.pyramid.face.model
    colors = {model.at(addr) for cell in runner.pyramid.cells for addr in cell.addresses}
    off = (0, 0, 0, 0)
    assert colors == {off, green.rgbw256}


def test_bad_settings_are_skipped(runner, playlist):
    add_entry(playlist, 'Good', {'Gone': SAVED_SIZE, 'Size': SAVED_SIZE})
    runner.next_show()
    assert runner.show.knobs['Size'] == SAVED_SIZE
    assert list(runner.show.knobs) == ['Size']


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


@pytest.mark.parametrize(('value', 'expected'), [(0.0, 0.5), (0.25, 0.75), (0.5, 1.0), (1.0, 2.0)])
def test_speed_interpolation(value, expected):
    assert speed_interpolation(value) == pytest.approx(expected)


@pytest.mark.parametrize('speed', [0.5, 1.0, 2.0])
def test_higher_speed_shortens_the_time_between_frames(runner, monkeypatch, speed):
    waits = []

    def wait(seconds):
        waits.append(seconds)
        runner.shutdown.set()  # stop after one frame

    monkeypatch.setattr(runner.shutdown, 'wait', wait)
    send(runner, SpeedCmd(speed))
    runner.run()
    assert waits == [pytest.approx(FRAME_DELAY / speed)]


def test_status_has_the_values_in_use(runner, playlist):
    def latest_sizes():
        (knob,) = runner.status.knobs
        return knob['value'].default, knob.get('setting')

    runner.next_show('Good')
    assert latest_sizes() == (DEFAULT_SIZE, None)

    add_entry(playlist, 'Good', {'Size': SAVED_SIZE})
    runner.next_show()
    assert latest_sizes() == (DEFAULT_SIZE, SAVED_SIZE)

    while not runner.status_queue.empty():
        runner.status_queue.get_nowait()
    send(runner, ShowKnobCmd(show='Good', name='Size', value=OTHER_SAVED_SIZE))
    (knob,) = runner.status_queue.get_nowait().knobs  # the page hears about it right away
    assert knob['setting'] == OTHER_SAVED_SIZE
