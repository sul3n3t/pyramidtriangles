"""Tests the JSON endpoints which the web page uses."""

import json
import queue
import time

import cherrypy

from pyramidtriangles.playlist import Playlist
from pyramidtriangles.show_runner import BrightnessCmd, RunShowCmd, ShowKnobCmd, SpeedCmd, Status
from pyramidtriangles.web import Web

from . import web_case

command_queue = queue.Queue()
status_queue = queue.Queue()


class WebApiTest(web_case.WebCase):
    @staticmethod
    def setup_server():
        Playlist.setup_database()
        cherrypy.tree.mount(Web(command_queue, status_queue), '/', Web.build_config({}))

    def setUp(self):
        super().setUp()
        Playlist().clear()
        while not command_queue.empty():
            command_queue.get()

    def request(self, method, url, data=None, status=200):
        """Sends a JSON request, and returns the decoded response."""
        body = '' if data is None else json.dumps(data)
        self.getPage(
            url=url,
            headers=[('Content-Type', 'application/json'), ('Content-Length', str(len(body)))],
            method=method,
            body=body or None,
        )
        self.assertStatus(status)
        return json.loads(self.body) if status == 200 else None

    def test_status_brightness_speed(self):
        status_queue.put(
            Status(
                show='Warp',
                show_start_time=time.perf_counter(),
                max_show_time=60,
                brightness_scale=0.5,
                speed_scale=2.0,
                knobs=[],
            )
        )
        status = self.request('GET', '/status')
        assert status['show'] == 'Warp'
        assert 55 <= status['seconds_remaining'] <= 60
        assert self.request('GET', '/brightness') == {'value': 50}
        assert self.request('GET', '/speed') == {'value': 2.0}
        assert self.request('GET', '/cycle_time') == {'value': 60}

    def test_set_brightness_and_speed(self):
        self.request('POST', '/brightness', {'value': 25})
        assert command_queue.get_nowait() == BrightnessCmd(0.25)
        self.request('POST', '/speed', {'value': 1.5})
        assert command_queue.get_nowait() == SpeedCmd(1.5)

    def test_missing_parameters(self):
        for method, url in [
            ('POST', '/brightness'),
            ('POST', '/speed'),
            ('POST', '/cycle_time'),
            ('POST', '/shows'),
            ('POST', '/show_knob'),
            ('POST', '/playlist'),
            ('PUT', '/playlist'),
        ]:
            self.request(method, url, {}, status=400)
        assert command_queue.empty()

    def test_playlist(self):
        self.request('POST', '/playlist', {'show': 'Warp'})
        data = self.request('POST', '/playlist', {'show': 'UpDown'})
        assert [show for _, show in data['playlist']] == ['Warp', 'UpDown']
        assert data['playing'] is None
        warp_id, up_down_id = [entry_id for entry_id, _ in data['playlist']]

        self.request('PUT', '/playlist', {'entry_id': up_down_id})
        assert command_queue.get_nowait() == RunShowCmd(entry_id=up_down_id)
        assert Playlist().play(up_down_id).show == 'UpDown'

        self.request('DELETE', f'/playlist/entries/{warp_id}')
        assert self.request('GET', '/playlist') == {'playlist': [[up_down_id, 'UpDown']], 'playing': up_down_id}
        self.request('DELETE', '/playlist')
        assert self.request('GET', '/playlist') == {'playlist': [], 'playing': None}

    def test_playlist_entry_settings_are_merged(self):
        ((entry_id, _),) = self.request('POST', '/playlist', {'show': 'Warp'})['playlist']
        url = f'/playlist/entries/{entry_id}'
        color = {'h': 0.5, 's': 1.0, 'v': 1.0}
        assert self.request('GET', url) == {}
        assert self.request('POST', url, {'Base Color': color}) == {'Base Color': color}
        assert self.request('POST', url, {'Speed': 1.5}) == {'Base Color': color, 'Speed': 1.5}

        self.request('DELETE', url)
        self.request('GET', url, status=404)
        self.request('POST', url, {'Speed': 1.5}, status=404)

    def test_show_knob(self):
        (knob,) = self.request('GET', '/show_knob/Warp')
        assert (knob['name'], knob['type']) == ('Base Color', 'HSVKnob')
        assert set(knob['value']['default']) == set('hsv')
        assert self.request('GET', '/show_knob/UpDown') == []

        self.request('POST', '/show_knob', {'show': 'ColorPulse', 'name': 'Steps', 'value': 5})
        assert command_queue.get_nowait() == ShowKnobCmd(show='ColorPulse', name='Steps', value=5)

        self.request(
            'POST', '/show_knob', {'show': 'Warp', 'name': 'Base Color', 'value': {'h': 0.5, 's': 1.0, 'v': 1.0}}
        )
        assert command_queue.get_nowait().value.hsv == (0.5, 1.0, 1.0)

        # the color picker sends a null hue for black, white and grays
        self.request('POST', '/show_knob', {'show': 'Warp', 'name': 'Base Color', 'value': {'h': None, 's': 0, 'v': 1}})
        assert command_queue.get_nowait().value.hsv == (0, 0, 1)

        self.request('POST', '/show_knob', {'show': 'Warp', 'name': 'Base Color', 'value': {'h': 0.5}}, status=400)
        self.request(
            'POST',
            '/show_knob',
            {'show': 'Warp', 'name': 'Base Color', 'value': {'h': 1.5, 's': 1, 'v': 1}},
            status=400,
        )
        assert command_queue.empty()
