import sqlite3

from pyramidtriangles.show_picker import ShowPicker


def test_picks_a_random_show_when_the_playlist_fails(playlist, monkeypatch):
    def fail():
        raise sqlite3.OperationalError

    picker = ShowPicker()
    monkeypatch.setattr(picker.playlist, 'next', fail)
    pick = picker.next()
    assert pick.show in picker.shows.values()
