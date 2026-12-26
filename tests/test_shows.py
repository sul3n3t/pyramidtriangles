from pyramidtriangles.grid import Pyramid
from pyramidtriangles.shows import Show, load_shows


def test_load_shows():
    load_shows.cache_clear()  # other tests may have loaded shows before this file was imported
    names = {name for (name, cls) in load_shows()}
    assert {
        'LeftToRight',
        'LeftToRightAndBack',
        'Random',
        'UpDown',
    }.issubset(names)
    assert 'DebugShow' in names
    assert 'DisabledShow' not in names


class DebugShow(Show, debug=True):
    def __init__(self, pyramid: Pyramid) -> None:
        ...

    def next_frame(self):
        ...


class DisabledShow(Show, disable=True):
    def __init__(self, pyramid: Pyramid) -> None:
        ...

    def next_frame(self):
        ...
