from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

THREADS = 8
ROUNDS = 50  # enough that unlocked code almost always fails


def second(items):
    return items[1]


def test_controller(playlist):
    assert playlist.current_playlist() == []

    playlist.append('Show 1')
    assert list(map(second, playlist.current_playlist())) == ['Show 1']
    playlist.append('Show 2')
    assert list(map(second, playlist.current_playlist())) == ['Show 1', 'Show 2']
    playlist.append('Show 3')
    assert list(map(second, playlist.current_playlist())) == ['Show 1', 'Show 2', 'Show 3']
    playlist.append('Show 4')
    assert list(map(second, playlist.current_playlist())) == ['Show 1', 'Show 2', 'Show 3', 'Show 4']

    (second_id, _) = playlist.current_playlist()[1]
    playlist.delete(second_id)
    assert list(map(second, playlist.current_playlist())) == ['Show 1', 'Show 3', 'Show 4']

    playlist.clear()
    assert playlist.current_playlist() == []


def test_controller_looping(playlist):
    playlist.append('Show 1')
    playlist.append('Show 2')
    playlist.append('Show 3')
    playlist.append('Show 4')
    playlist.delete(playlist.current_playlist()[1][0])
    assert list(map(second, playlist.current_playlist())) == ['Show 1', 'Show 3', 'Show 4']

    assert [playlist.next().show for _ in range(5)] == \
           ['Show 1', 'Show 3', 'Show 4', 'Show 1', 'Show 3']


def test_controller_empty(playlist):
    assert playlist.current_playlist() == []
    # Effective no-op
    playlist.clear()
    assert playlist.next() is None


def test_controller_bad_delete_ignored(playlist):
    assert playlist.current_playlist() == []
    playlist.delete(0)


def test_controller_play(playlist):
    assert playlist.current_playlist() == []
    assert playlist.play(0) is None
    assert playlist.next() is None

    playlist.append('Show 1')
    playlist.append('Show 2')
    playlist.append('Show 3')
    playlist.append('Show 4')

    for (i, show) in enumerate(['Show 1', 'Show 2', 'Show 3']):
        index = playlist.current_playlist()[i][0]
        assert playlist.play(index).show == show
        assert playlist.current_entry() == index
    assert playlist.next().show == 'Show 4'  # carries on after the entry that was picked


def test_play_deleted_entry_changes_nothing(playlist):
    first, _, third = [playlist.append(f'Show {i}') for i in (1, 2, 3)]
    playlist.play(first)
    playlist.delete(third)
    assert playlist.play(third) is None
    assert playlist.current_entry() == first
    assert playlist.next().show == 'Show 2'


def test_entry_ids_are_not_reused(playlist):
    playlist.append('Show 1')
    deleted = playlist.append('Show 2')
    playlist.play(deleted)
    playlist.delete(deleted)
    assert playlist.append('Show 3') != deleted
    assert playlist.next().show == 'Show 3'  # not skipped as if it had been played already

    last = playlist.current_playlist()[-1][0]
    playlist.clear()
    assert playlist.append('Show 4') > last


def test_next_includes_settings(playlist):
    settings = {'Speed': 0.5}
    playlist.update_settings(playlist.append('Show 1'), settings)
    playlist.append('Show 2')
    assert playlist.next() == ('Show 1', settings)
    assert playlist.next() == ('Show 2', {})
    assert playlist.next() == ('Show 1', settings)  # also after looping


def test_controller_settings(playlist):
    id1 = playlist.append('Show 1')
    assert playlist.get_settings(id1) == {}

    setting1 = {"Speed": 0.5}
    assert playlist.update_settings(id1, setting1) == setting1
    assert playlist.get_settings(id1) == setting1

    setting2 = {
        "Color": {
            "h": 1.0,
            "s": 1.0,
            "v": 1.0,
        },
    }
    assert playlist.update_settings(id1, setting2) == setting1 | setting2
    assert playlist.get_settings(id1) == setting1 | setting2


def test_settings_of_missing_entry(playlist):
    deleted = playlist.append('Show 1')
    playlist.delete(deleted)
    with pytest.raises(KeyError):
        playlist.get_settings(deleted)
    with pytest.raises(KeyError):
        playlist.update_settings(deleted, {'Speed': 0.5})


def run_together(*functions):
    """Runs each function in its own thread, all starting at the same moment, and raises any error."""
    barrier = Barrier(len(functions))

    def run(function):
        barrier.wait()
        return function()

    with ThreadPoolExecutor(len(functions)) as pool:
        return list(pool.map(run, functions))


def test_simultaneous_settings_are_all_kept(playlist):
    names = [f'Knob {i}' for i in range(THREADS)]
    for _ in range(ROUNDS):
        entry = playlist.append('Show 1')
        run_together(*[lambda name=name: playlist.update_settings(entry, {name: 1}) for name in names])
        assert set(playlist.get_settings(entry)) == set(names)


def test_threads_can_read_and_write_together(playlist):
    entry = playlist.append('Show 1')

    def repeat(function):
        return lambda: [function() for _ in range(ROUNDS)]

    run_together(
        repeat(lambda: playlist.append('Show 2')),
        repeat(lambda: playlist.update_settings(entry, {'Speed': 1})),
        repeat(playlist.next),
        repeat(playlist.current_playlist),
        repeat(playlist.current_entry),
    )
    assert len(playlist.current_playlist()) == 1 + ROUNDS
