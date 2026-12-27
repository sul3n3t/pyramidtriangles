"""
ShowPicker decides which show runs next. It doesn't start shows, which is up to the ShowRunner.
"""

import sqlite3
from collections import deque
from collections.abc import Callable, Iterable
from logging import getLogger
from typing import NamedTuple

from .playlist import Playlist, PlaylistEntry, Settings
from .shows import Show, load_shows, random_shows

logger = getLogger(__name__)


class Pick(NamedTuple):
    """A show to run, and the settings that it starts with."""

    show: type[Show]
    settings: Settings


class ShowPicker:
    def __init__(self, first_shows: Iterable[str] = ()):
        # map of names -> show constructors
        self.shows = dict(load_shows())
        # names of shows to play once, before the playlist
        self.first_shows = deque(first_shows)
        self.playlist = Playlist()
        self.random_shows = random_shows()

    def next(self) -> Pick:
        """
        Picks the show whose turn it is, in priority of:
            1. Next of the shows to play first
            2. Next show in playlist, with the settings saved on its entry
            3. Show from semi-random sequence generator
        """
        if self.first_shows and (pick := self.named(self.first_shows.popleft())):
            return pick
        return self._from_playlist(self.playlist.next) or self.random()

    def named(self, name: str) -> Pick | None:
        """Picks a show by name, or returns None if there is no such show."""
        if name not in self.shows:
            logger.warning(f'unknown show: {name}')
            return None
        return Pick(self.shows[name], {})

    def entry(self, entry_id: int) -> Pick | None:
        """Picks a playlist entry, or returns None if it was deleted. The playlist carries on from there."""
        return self._from_playlist(lambda: self.playlist.play(entry_id))

    def random(self) -> Pick:
        logger.info('choosing random show')
        _, show = next(self.random_shows)
        return Pick(show, {})

    def _from_playlist(self, get_entry: Callable[[], PlaylistEntry | None]) -> Pick | None:
        """Picks the show of an entry, or a random one if the entry names a show that doesn't exist."""
        try:
            entry = get_entry()
        except sqlite3.DatabaseError as e:
            logger.error(f'error getting show from playlist, skipping: {e}')
            return None
        if entry is None:
            return None
        pick = self.named(entry.show)
        return pick._replace(settings=entry.settings) if pick else self.random()
