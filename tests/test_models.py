import socket
import threading

import pytest

from pyramidtriangles.color import RGB
from pyramidtriangles.grid import Coordinate, Pyramid
from pyramidtriangles.model import Model, sacn_model
from pyramidtriangles.model.null import NullModel
from pyramidtriangles.model.simulator import SimulatorModel


class FakeOutput:
    multicast = False
    dmx_data = None


class FakeSender:
    """Stands in for sacn.sACNsender, so that tests don't use the network."""

    def __init__(self, **kwargs):
        self.outputs = {}
        self.running = False

    def start(self):
        self.running = True

    def stop(self):
        self.running = False

    def activate_output(self, universe):
        self.outputs[universe] = FakeOutput()

    def deactivate_output(self, universe):
        self.outputs.pop(universe, None)

    def __getitem__(self, universe):
        return self.outputs[universe]


@pytest.fixture
def sacn(monkeypatch):
    monkeypatch.setattr(sacn_model.sacn, 'sACNsender', FakeSender)
    return sacn_model.sACN('127.0.0.1')


def test_sacn_sends_colors(sacn):
    pyramid = Pyramid.build_single(sacn)
    sacn.activate(pyramid.cells)
    sender = sacn.sender
    assert sender.running
    assert sorted(sender.outputs) == sorted(sacn.universes)
    assert all(output.multicast for output in sender.outputs.values())

    cell = pyramid.face[Coordinate(0, 0)]
    pyramid.face.set(cell, RGB(255, 0, 0))
    pyramid.go()
    first = cell.addresses[0]
    data = sender[first.universe.id].dmx_data
    assert tuple(data[first.offset : first.offset + 4]) == (255, 0, 0, 0)

    sacn.brightness = 0.0
    pyramid.face.set(cell, RGB(255, 0, 0))
    pyramid.go()
    assert not any(sender[first.universe.id].dmx_data)

    sacn.stop()
    assert not sender.running
    assert not sender.outputs


def test_sacn_rejects_unknown_universe(sacn):
    pyramid = Pyramid.build_single(sacn)  # never activated, so there are no universes
    with pytest.raises(IndexError):
        pyramid.face.set(Coordinate(0, 0), RGB(255, 0, 0))


def test_sacn_survives_network_failure(monkeypatch):
    """Uses the real sender. The lights must come on once the network is up, and return after a cable is unplugged."""
    network_down = threading.Event()
    failed, sent = threading.Event(), threading.Event()
    network_down.set()

    class UnreliableSocket(socket.socket):
        def bind(self, address):
            raise OSError('Cannot assign requested address')

        def sendto(self, *args):
            if network_down.is_set():
                failed.set()
                raise OSError('Network is unreachable')
            sent.set()

    monkeypatch.setattr(socket, 'socket', UnreliableSocket)
    model = sacn_model.sACN('192.168.0.2')
    pyramid = Pyramid.build_single(model)
    model.activate(pyramid.cells)
    try:
        for _ in range(2):  # not up yet when the program starts, then unplugged
            network_down.set()
            failed.clear()
            pyramid.go()
            assert failed.wait(5)

            network_down.clear()
            sent.clear()
            pyramid.go()
            assert sent.wait(5)
    finally:
        model.stop()


def test_simulator_protocol():
    """Processing expects lines of `cell_id r,g,b`."""
    with socket.create_server(('127.0.0.1', 0)) as server:
        server.settimeout(5)
        model = SimulatorModel('127.0.0.1', port=server.getsockname()[1])
        connection, _ = server.accept()
        with connection, connection.makefile() as lines:
            connection.settimeout(5)
            pyramid = Pyramid.build_single(model)
            pyramid.face.set(Coordinate(10, 10), RGB(1, 2, 3))  # apex, which is cell 0
            pyramid.go()
            model.stop()
            assert lines.readlines() == ['0 1,2,3\n'] * 8  # once per pixel


def test_null_model():
    model = NullModel()
    assert isinstance(model, Model)
    assert repr(model) == 'NullModel'
    assert 'NullModel' in repr(Pyramid.build_single(model).face)
