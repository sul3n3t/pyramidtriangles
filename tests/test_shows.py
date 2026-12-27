import re
from pathlib import Path

from pyramidtriangles import shows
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
    def __init__(self, pyramid: Pyramid) -> None: ...

    def next_frame(self): ...


class DisabledShow(Show, disable=True):
    def __init__(self, pyramid: Pyramid) -> None: ...

    def next_frame(self): ...


def test_example_show_in_the_guide(pyramid, monkeypatch):
    """The example in AGENTS.md has to work when it is pasted into a new file."""
    monkeypatch.setattr(shows, 'registry', set())  # so that other tests don't find the example
    guide = (Path(__file__).parent.parent / 'AGENTS.md').read_text()
    (example,) = re.findall(r'```python\n(.*?)```', guide, flags=re.DOTALL)
    module = {'__name__': 'pyramidtriangles.shows.example', '__package__': 'pyramidtriangles.shows'}
    exec(example, module)

    show = module['Example'](pyramid)
    assert show.description()
    assert next(show.next_frame()) > 0
    assert pyramid.face.model.lit_by_universe()
