"""
Tests the web page in a real browser, as a person would use it.

These load the built page from js/build, which is what Python serves, so rebuild it after changing js/src. The server
has the real endpoints, but no show is running: a test puts a Status on the queue to say what is playing, and looks at
the commands that the page's requests put on the other queue.

They need Chrome or Playwright's Chromium. See AGENTS.md.
"""

import os
import queue
import threading
import time

import cherrypy
import pytest
from cheroot import wsgi
from cherrypy.lib import gctools
from playwright.sync_api import Error, Page, expect, sync_playwright

from pyramidtriangles.color import HSV
from pyramidtriangles.playlist import Playlist
from pyramidtriangles.show_runner import BrightnessCmd, RunShowCmd, RuntimeCmd, ShowKnobCmd, SpeedCmd, Status
from pyramidtriangles.shows import HSVKnob, Knobs, ValueKnob, load_shows
from pyramidtriangles.web import Web

STATUS_POLL = 2000  # milliseconds between the page's requests for /status, from js/src/state.svelte.js
PLAYLIST_POLL = 1000  # the same for /playlist
REQUEST_TIMEOUT = 5  # seconds

RED, BLUE = '#ff0000', '#0000ff'
BLUE_HSV = {'h': 240 / 360, 's': 1, 'v': 1}

# Real shows with different knobs, because the playlist's settings come from the shows themselves.
COLOR_SHOW, COLOR_KNOB = 'Warp', 'Base Color'
NUMBER_SHOW, FRACTION_KNOB, WHOLE_KNOB = 'ColorPulse', 'Low Saturation', 'Steps'
NO_KNOB_SHOW = 'UpDown'


@pytest.fixture(scope='module')
def browser():
    with sync_playwright() as playwright:
        for channel in (None, 'chrome'):  # Playwright's own Chromium, or else an installed Chrome
            try:
                browser = playwright.chromium.launch(channel=channel)
                break
            except Error as e:
                error = e.message
        else:
            message = f'no browser for the web page tests, run `playwright install chromium`: {error}'
            # Skipping is fine on a machine without a browser, but CI must not pass without running these.
            pytest.fail(message) if os.environ.get('CI') else pytest.skip(message)
        yield browser
        browser.close()


def make_status(show, knobs=(), max_show_time=60, brightness_scale=1.0, speed_scale=1.0):
    return Status(
        show=show,
        show_start_time=time.perf_counter(),
        max_show_time=max_show_time,
        brightness_scale=brightness_scale,
        speed_scale=speed_scale,
        knobs=knobs and knobs.json_array,
    )


class App:
    """
    The page, open in a browser, and both ends of the queues behind it.

    Everything that depends on the page's HTML is in this class, so that a redesign changes this and not the tests.
    """

    def __init__(self, page: Page, url: str, commands: queue.Queue, statuses: queue.Queue):
        self.page = page
        self.url = url
        self.commands = commands
        self.statuses = statuses

    def open(self):
        self.page.goto(self.url)
        expect(self.show_row(COLOR_SHOW)).to_be_visible()

    def runs(self, show, knobs=(), **changes):
        """Pretends that the show runner is running this show, and lets the page find out."""
        self.statuses.put(make_status(show, knobs, **changes))
        self.page.clock.fast_forward(STATUS_POLL)

    def next_command(self):
        """The next command that the page caused, waiting for its request to arrive."""
        self.wait_until(lambda: not self.commands.empty())
        return self.commands.get_nowait()

    def wait_until(self, condition):
        """Waits for something on the server. Gives up quietly, so check the result."""
        deadline = time.monotonic() + REQUEST_TIMEOUT
        while not condition() and time.monotonic() < deadline:
            self.page.wait_for_timeout(10)  # unlike time.sleep, this lets Playwright handle events

    def panel(self, title):
        """One of the gray boxes, by its heading."""
        return self.page.locator('section').filter(has=self.page.get_by_role('heading', name=title))

    @property
    def now_playing(self):
        return self.panel('Now Playing')

    def show_row(self, name):
        return self.panel('Show Selector').get_by_role('listitem').filter(has=self.page.get_by_text(name, exact=True))

    def play_button(self, name):
        return self.show_row(name).get_by_role('button', name=f'Play {name}', exact=True)

    def add_button(self, name):
        return self.show_row(name).get_by_role('button', name=f'Add {name} to playlist', exact=True)

    @property
    def playlist_rows(self):
        return self.panel('Playlist').get_by_role('listitem')

    def expect_playlist(self, names):
        expect(self.playlist_rows.locator('> button:first-child')).to_have_text(names)

    @staticmethod
    def settings_button(row):
        """The gear, which is only there if the show has knobs."""
        return row.get_by_role('button', name='settings')

    @staticmethod
    def playing_mark(row):
        return row.get_by_label('Playing')

    @staticmethod
    def click_playlist_row(row):
        """Clicks the middle of the row, away from the name and the buttons."""
        row.click()

    @staticmethod
    def click_playlist_name(row):
        name_offset = {'x': 30, 'y': 20}  # pixels, just after the space for the playing mark
        row.get_by_role('button').first.click(position=name_offset)

    @staticmethod
    def delete_button(row):
        return row.get_by_role('button', name='Remove')

    def open_settings(self, row):
        self.settings_button(row).click()
        dialog = self.page.get_by_role('dialog')
        expect(dialog).to_be_visible()
        return dialog

    @staticmethod
    def slider(parent, label):
        return parent.get_by_role('slider', name=label, exact=True)

    @staticmethod
    def expect_slider(slider, value):
        expect(slider).to_have_value(str(value))


@pytest.fixture
def app(browser):
    Playlist.setup_database()
    commands, statuses = queue.Queue(), queue.Queue()
    statuses.put(make_status(NO_KNOB_SHOW))  # the show runner always sends one before the page can load
    # The web server without CherryPy's engine, which is global and would clash with the other web tests. They load a
    # plugin that counts requests and fails if the engine didn't start it.
    gctools.request_counter.start()
    wsgi_app = cherrypy.Application(Web(commands, statuses), '', Web.build_config())
    wsgi_app.log.screen = False
    wsgi_app.log.access_log.disabled = True
    server = wsgi.Server(('127.0.0.1', 0), wsgi_app)  # 0 makes the system choose a free port
    server.prepare()
    thread = threading.Thread(target=server.serve, daemon=True)
    thread.start()

    page = browser.new_page()
    page.clock.install()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    yield App(page, 'http://{}:{}/'.format(*server.bind_addr), commands, statuses)
    page.close()
    server.stop()
    thread.join()
    assert errors == []


def make_knobs(**knobs):
    result = Knobs()
    for name, knob in knobs.items():
        result.register(name, knob)
    return result


def test_lists_every_show(app):
    app.open()
    for name, show in load_shows():
        expect(app.show_row(name)).to_contain_text(show.description())


def test_play_button_runs_show(app):
    app.open()
    app.play_button(NO_KNOB_SHOW).click()
    assert app.next_command() == RunShowCmd(NO_KNOB_SHOW)


def test_header_shows_running_show_and_counts_down(app):
    show_time = 60
    header = app.page.get_by_role('navigation')
    app.open()
    expect(header).to_contain_text('loading')
    app.runs(COLOR_SHOW, max_show_time=show_time)
    expect(header).to_contain_text(f'running {COLOR_SHOW}')
    expect(header).not_to_contain_text(' 0 seconds')  # which it says for the first half second

    def seconds_left():
        return int(header.inner_text().split(' : ')[1].split()[0])

    # Leave the page's next requests unanswered, so that it has to count by itself.
    app.page.route('**/status', lambda route: None)
    first = seconds_left()
    assert 0 < first <= show_time
    expect(header).not_to_contain_text(f' {first} seconds')
    assert seconds_left() < first


def test_global_settings_start_from_the_current_values(app):
    brightness, seconds, speed = 50, 90, 150
    app.statuses.put(
        make_status(NO_KNOB_SHOW, max_show_time=seconds, brightness_scale=brightness / 100, speed_scale=speed / 100)
    )
    app.open()
    settings = app.panel('Global Settings')
    app.expect_slider(app.slider(settings, 'Brightness'), brightness)
    app.expect_slider(app.slider(settings, 'Show duration (s)'), seconds)
    app.expect_slider(app.slider(settings, 'Speed Percentage'), speed)


@pytest.mark.parametrize(
    ('label', 'start', 'step', 'command'),
    [
        ('Brightness', 100, 1, lambda value: BrightnessCmd(value / 100)),
        ('Show duration (s)', 60, 10, RuntimeCmd),
        ('Speed Percentage', 100, 25, lambda value: SpeedCmd(value / 100)),
    ],
)
def test_global_setting_sliders_send_changes(app, label, start, step, command):
    app.open()
    slider = app.slider(app.panel('Global Settings'), label)
    app.expect_slider(slider, start)
    slider.press('ArrowLeft')
    app.expect_slider(slider, start - step)
    assert app.next_command() == command(start - step)


def test_add_to_playlist_delete_and_reset(app):
    app.open()
    for count, name in enumerate([COLOR_SHOW, NO_KNOB_SHOW, NUMBER_SHOW], start=1):
        app.add_button(name).click()
        expect(app.playlist_rows).to_have_count(count)  # or the requests could arrive in another order
    app.expect_playlist([COLOR_SHOW, NO_KNOB_SHOW, NUMBER_SHOW])

    app.delete_button(app.playlist_rows.nth(1)).click()
    app.expect_playlist([COLOR_SHOW, NUMBER_SHOW])
    assert [show for _, show in Playlist().current_playlist()] == [COLOR_SHOW, NUMBER_SHOW]

    app.panel('Playlist').get_by_role('button', name='Reset').click()
    expect(app.playlist_rows).to_have_count(0)
    assert Playlist().current_playlist() == []
    assert app.commands.empty()  # editing the playlist doesn't interrupt the lights


def test_clicking_a_playlist_row_plays_it(app):
    Playlist().append(COLOR_SHOW)
    second_id = Playlist().append(NO_KNOB_SHOW)
    app.open()
    app.page.clock.fast_forward(PLAYLIST_POLL)
    app.click_playlist_row(app.playlist_rows.nth(1))
    assert app.next_command() == RunShowCmd(entry_id=second_id)
    expect(app.playing_mark(app.playlist_rows.nth(1))).to_be_visible()
    expect(app.playing_mark(app.playlist_rows.nth(0))).to_have_count(0)


def test_clicking_a_show_name_in_the_playlist_plays_it(app):
    entry_id = Playlist().append(NO_KNOB_SHOW)
    app.open()
    app.page.clock.fast_forward(PLAYLIST_POLL)
    app.click_playlist_name(app.playlist_rows.first)
    assert app.next_command() == RunShowCmd(entry_id=entry_id)


def test_playlist_settings_are_saved_and_shown_again(app):
    entry_id = Playlist().append(NUMBER_SHOW)

    def open_settings():
        app.open()
        app.page.clock.fast_forward(PLAYLIST_POLL)
        return app.open_settings(app.playlist_rows.first)

    # From shows/color_pulse.py. The page shows a knob that goes from 0 to 1 as a percentage.
    saturation, saturation_step = 80, 5
    steps = 3
    dialog = open_settings()
    app.expect_slider(app.slider(dialog, FRACTION_KNOB), saturation)
    app.expect_slider(app.slider(dialog, WHOLE_KNOB), steps)

    saturation -= saturation_step
    steps += 1
    app.slider(dialog, FRACTION_KNOB).press('ArrowLeft')
    app.slider(dialog, WHOLE_KNOB).press('ArrowRight')
    dialog.get_by_label(COLOR_KNOB).fill(BLUE)
    expected = {FRACTION_KNOB: pytest.approx(saturation / 100), WHOLE_KNOB: steps, COLOR_KNOB: pytest.approx(BLUE_HSV)}
    app.wait_until(lambda: len(Playlist().get_settings(entry_id)) == len(expected))
    assert Playlist().get_settings(entry_id) == expected

    dialog = open_settings()  # reloads the page
    app.expect_slider(app.slider(dialog, FRACTION_KNOB), saturation)
    app.expect_slider(app.slider(dialog, WHOLE_KNOB), steps)
    expect(dialog.get_by_label(COLOR_KNOB)).to_have_value(BLUE)


def test_settings_dialog_closes_from_outside_but_not_by_dragging_out(app):
    Playlist().append(COLOR_SHOW)
    app.open()
    app.page.clock.fast_forward(PLAYLIST_POLL)
    dialog = app.open_settings(app.playlist_rows.first)
    mouse, outside, title = app.page.mouse, (1, 1), dialog.get_by_role('heading').bounding_box()

    mouse.move(title['x'], title['y'])
    mouse.down()
    mouse.move(*outside)
    mouse.up()
    expect(dialog).to_be_visible()

    mouse.click(*outside)
    expect(dialog).to_be_hidden()


def test_settings_button_needs_knobs(app):
    Playlist().append(NO_KNOB_SHOW)
    Playlist().append(COLOR_SHOW)
    app.open()
    app.page.clock.fast_forward(PLAYLIST_POLL)
    expect(app.settings_button(app.playlist_rows.nth(1))).to_be_visible()
    expect(app.settings_button(app.playlist_rows.nth(0))).to_have_count(0)


def test_playlist_setting_of_zero_is_shown_again(app):
    entry_id = Playlist().append(NUMBER_SHOW)
    Playlist().update_settings(entry_id, {FRACTION_KNOB: 0})
    app.open()
    app.page.clock.fast_forward(PLAYLIST_POLL)
    app.expect_slider(app.slider(app.open_settings(app.playlist_rows.first), FRACTION_KNOB), 0)


def test_settings_stay_with_their_entry_when_another_is_deleted(app):
    Playlist().append(COLOR_SHOW)
    Playlist().append(NO_KNOB_SHOW)
    app.open()
    app.page.clock.fast_forward(PLAYLIST_POLL)
    expect(app.settings_button(app.playlist_rows.first)).to_be_visible()
    app.delete_button(app.playlist_rows.first).click()
    app.expect_playlist([NO_KNOB_SHOW])
    expect(app.settings_button(app.playlist_rows.first)).to_have_count(0)


def test_now_playing_changes_the_running_show(app):
    level, level_step, count = 0.5, 0.05, 3
    app.open()
    expect(app.now_playing).to_have_count(0)
    app.runs(
        'Example',
        make_knobs(
            Level=ValueKnob(default=level, min=0.0, max=1.0, step=level_step),
            Count=ValueKnob(default=count, min=1, max=8, step=1),
            Color=HSVKnob(default=HSV(0.0, 1.0, 1.0)),  # red
        ),
    )
    expect(app.now_playing).to_contain_text('Now Playing - Example')

    level_slider, count_slider = app.slider(app.now_playing, 'Level'), app.slider(app.now_playing, 'Count')
    app.expect_slider(level_slider, round(level * 100))  # a knob that goes from 0 to 1 is shown as a percentage
    level_slider.press('ArrowRight')
    assert app.next_command() == ShowKnobCmd('Example', 'Level', pytest.approx(level + level_step))

    app.expect_slider(count_slider, count)
    count_slider.press('ArrowLeft')
    assert app.next_command() == ShowKnobCmd('Example', 'Count', count - 1)

    color = app.now_playing.get_by_label('Color')
    expect(color).to_have_value(RED)
    color.fill(BLUE)
    command = app.next_command()
    assert (command.show, command.name) == ('Example', 'Color')
    assert command.value.hsv == pytest.approx(tuple(BLUE_HSV.values()))


def test_percentage_is_shown_without_floating_point_error(app):
    level = 0.55  # times 100 is 55.00000000000001
    app.open()
    app.runs('Example', make_knobs(Level=ValueKnob(default=level, min=0.0, max=1.0, step=0.05)))
    expect(app.now_playing.get_by_role('status')).to_have_text('55')


def test_now_playing_hides_for_a_show_without_knobs(app):
    app.open()
    app.runs(COLOR_SHOW, make_knobs(Color=HSVKnob(default=HSV(0.0, 1.0, 1.0))))
    expect(app.now_playing).to_be_visible()
    app.runs(NO_KNOB_SHOW)
    expect(app.now_playing).to_have_count(0)


@pytest.mark.parametrize('second_show', ['Second', 'First'])  # an entry can be followed by another of the same show
def test_now_playing_starts_over_for_the_next_show(app, second_show):
    def knobs(default):
        return make_knobs(Count=ValueKnob(default=default, min=1, max=8, step=1))

    first_default, second_default = 3, 6
    app.open()
    app.runs('First', knobs(first_default))
    app.expect_slider(app.slider(app.now_playing, 'Count'), first_default)
    app.runs(second_show, knobs(second_default))
    expect(app.now_playing).to_contain_text(second_show)
    app.expect_slider(app.slider(app.now_playing, 'Count'), second_default)


def test_now_playing_shows_the_values_in_use(app):
    default, setting = 3, 6
    knobs = make_knobs(
        Count=ValueKnob(default=default, min=0, max=8, step=1),
        Zero=ValueKnob(default=default, min=0, max=8, step=1),
        Color=HSVKnob(default=HSV(0.0, 1.0, 1.0)),
    )
    knobs.apply_settings({'Count': setting, 'Zero': 0, 'Color': BLUE_HSV})
    app.open()
    app.runs('Example', knobs)
    app.expect_slider(app.slider(app.now_playing, 'Count'), setting)
    app.expect_slider(app.slider(app.now_playing, 'Zero'), 0)
    expect(app.now_playing.get_by_label('Color')).to_have_value(BLUE)


def test_now_playing_keeps_a_change_when_the_status_is_updated(app):
    count = 3
    knobs = make_knobs(Count=ValueKnob(default=count, min=0, max=8, step=1))
    app.open()
    app.runs('Example', knobs)
    slider = app.slider(app.now_playing, 'Count')
    slider.press('ArrowRight')
    app.next_command()
    with app.page.expect_response('**/status'):
        app.page.clock.fast_forward(STATUS_POLL)
    app.expect_slider(slider, count + 1)
