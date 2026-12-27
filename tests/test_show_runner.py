import time
from queue import Empty, Queue
from threading import Event

import pytest

from pyramidtriangles import show_runner
from pyramidtriangles.color import HSV
from pyramidtriangles.messages import BrightnessCmd, ClearCmd, RunShowCmd, RuntimeCmd, ShowKnobCmd, SpeedCmd
from pyramidtriangles.show_picker import ShowPicker
from pyramidtriangles.show_runner import ShowRunner
from pyramidtriangles.shows import Show, ValueKnob
from pyramidtriangles.shows.warp import Warp

DEFAULT_SIZE = 1
SAVED_SIZE = 3
OTHER_SAVED_SIZE = 5
FRAME_DELAY = 0.001  # seconds
LONG_DELAY = 60.0  # seconds


class Good(Show, disable=True):
    """Runs forever."""

    def __init__(self, pyramid):
        self.knobs.register('Size', ValueKnob(default=DEFAULT_SIZE, min=0, max=5, step=1))

    def next_frame(self):
        while True:
            yield FRAME_DELAY


class Other(Good, disable=True):
    pass


class LongDelay(Good, disable=True):
    """Draws one frame, and the next one long after the test is over."""

    def next_frame(self):
        while True:
            yield LONG_DELAY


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
    r = ShowRunner(
        pyramid=pyramid,
        command_queue=Queue(),
        status_queue=Queue(),
        shutdown=Event(),
        max_showtime=60,
        picker=ShowPicker(),
    )
    r.picker.shows = {cls.__name__: cls for cls in (Good, Other, LongDelay, Short, CrashesInFrame, CrashesInInit)}
    r.picker.random_shows = iter(lambda: ('Good', Good), None)
    yield r
    r.stop()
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


def test_first_shows_play_once_before_the_playlist(runner, playlist):
    playlist.append('Short')
    runner.picker.first_shows.extend(['Good', 'Other'])
    runner.next_show('LongDelay')  # picking a show doesn't use up the first ones
    played = []
    for _ in range(4):
        runner.next_show()
        played.append(runner.show.name)
    assert played == ['Good', 'Other', 'Short', 'Short']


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
    runner.picker.shows['Warp'] = Warp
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
    runner.pyramid.clear(HSV(0.5, 1.0, 1.0))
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


class FakeClock:
    """A clock that only moves when a show draws or the runner waits."""

    def __init__(self):
        self.now = 100.0
        self.waits = []

    def perf_counter(self):
        return self.now

    def wait(self, seconds):
        self.waits.append(seconds)
        self.now += seconds

    def get_from(self, queue):
        """Returns a replacement for queue.get() that waits by this clock."""
        real_get = queue.get

        def get(block=True, timeout=None):
            try:
                return real_get(block=False)
            except Empty:
                if block:
                    self.wait(timeout)
                raise

        return get


@pytest.fixture
def clock(runner, monkeypatch):
    clock = FakeClock()
    monkeypatch.setattr(show_runner.time, 'perf_counter', clock.perf_counter)
    monkeypatch.setattr(runner.shutdown, 'wait', clock.wait)
    monkeypatch.setattr(runner.command_queue, 'get', clock.get_from(runner.command_queue))
    return clock


def run_frames(runner, clock, delay, drawing_times):
    """Runs one frame for each drawing time, and returns when each was finished."""

    class Slow(Good, disable=True):
        def next_frame(self):
            for drawing_time in drawing_times:
                finished.append(clock.now + drawing_time)
                clock.now += drawing_time
                yield delay
            runner.shutdown.set()

    finished = []
    runner.picker.shows['Slow'] = Slow
    runner.next_show('Slow')
    runner.run()
    return finished


def test_drawing_time_does_not_slow_the_show(runner, clock):
    start, delay = clock.now, 0.1
    drawing_times = [0.03, 0.06, 0.01, 0.03]
    finished = run_frames(runner, clock, delay, drawing_times)
    assert finished == pytest.approx([start + i * delay + drawing for i, drawing in enumerate(drawing_times)])


def test_late_frame_is_not_followed_by_a_rush(runner, clock):
    delay, late, quick = 0.1, 0.5, 0.01
    run_frames(runner, clock, delay, [late, quick, quick])
    assert clock.waits == pytest.approx([show_runner.MIN_PAUSE, delay - quick, delay - quick])


def test_pause_is_never_longer_than_the_delay(runner, clock):
    delay = show_runner.MIN_PAUSE / 5
    run_frames(runner, clock, delay, [2 * delay, 2 * delay])
    assert clock.waits == pytest.approx([delay, delay])


def test_frame_after_clearing_gets_its_full_time(runner, clock):
    delay = 0.1
    runner.next_show('Good')
    send(runner, ClearCmd())
    clock.waits.clear()
    runner._pause(delay)
    assert clock.waits == pytest.approx([delay])


def test_shutdown_stops_thread(runner):
    runner.start()
    wait_for_show(runner, 'Good')
    runner.stop()
    runner.join(5)
    assert not runner.is_alive()


def start_waiting(runner, show):
    """Starts the thread, and returns once it waits for the show's next frame."""
    drawn = Event()
    pause = runner._pause

    def pause_after_frame(delay):
        drawn.set()
        pause(delay)

    runner._pause = pause_after_frame
    runner.next_show(show)
    runner.start()
    assert drawn.wait(5)


def test_stop_does_not_wait_for_the_next_frame(runner):
    start_waiting(runner, 'LongDelay')
    runner.stop()
    runner.join(5)
    assert not runner.is_alive()


def test_picked_show_does_not_wait_for_the_next_frame(runner):
    start_waiting(runner, 'LongDelay')
    runner.command_queue.put(SpeedCmd('fast'))  # a bad command doesn't end the wait or the thread
    runner.command_queue.put(RunShowCmd('Other'))
    wait_for_show(runner, 'Other')


@pytest.mark.parametrize('waiting_for', ['end of show', 'recovery'])
def test_picked_show_ends_other_waits(runner, monkeypatch, waiting_for):
    monkeypatch.setattr(show_runner, 'FAILURE_PAUSE', LONG_DELAY)
    waits = {'end of show': lambda: runner._wait(LONG_DELAY), 'recovery': runner._recover}
    runner.next_show('Short')
    runner.command_queue.put(RunShowCmd('Other'))
    started = time.monotonic()
    waits[waiting_for]()
    assert runner.show.name == 'Other'
    assert time.monotonic() - started < LONG_DELAY / 2


def test_commands_do_not_change_when_the_next_frame_is_drawn(runner, clock):
    delay = 1.0
    runner.next_show('Good')
    start, show = clock.now, runner.show
    for cmd in (BrightnessCmd(0.5), SpeedCmd(2.0), ShowKnobCmd(show='Good', name='Size', value=SAVED_SIZE)):
        runner.command_queue.put(cmd)
    runner._pause(delay)
    assert clock.now == pytest.approx(start + delay)
    assert runner.show is show
    assert (runner.brightness_scale, runner.speed_scale) == (0.5, 2.0)
    assert show.knobs['Size'] == SAVED_SIZE


def test_picked_show_draws_right_away_and_keeps_its_delay(runner, clock):
    delay = 1.0
    runner.next_show('LongDelay')
    runner.command_queue.put(RunShowCmd('Good'))
    picked_at = clock.now
    runner._pause(LONG_DELAY)
    assert clock.now == picked_at
    runner._pause(delay)  # as if the picked show drew its first frame
    assert clock.now == pytest.approx(picked_at + delay)


@pytest.mark.parametrize('speed', [0.5, 1.0, 2.0])
def test_higher_speed_shortens_the_time_between_frames(runner, clock, speed):
    send(runner, SpeedCmd(speed))
    run_frames(runner, clock, FRAME_DELAY, [0.0])
    assert clock.waits == [pytest.approx(FRAME_DELAY / speed)]


def test_status_has_the_values_in_use(runner, playlist):
    def latest_sizes():
        (knob,) = runner.status.knobs
        return knob['value']['default'], knob.get('setting')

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
