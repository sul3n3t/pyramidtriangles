"""
Playlists are created as an optional way to set up a looped sequence of shows to run. It the
playlist is not used, a random show will be selected when one show is ending.

A playlist may contain multiple entries of the same show. Each playlist entry for a show may
contain different settings. A playlist might contain FuckYourBurn in green, then FuckYourBurn
again in purple at a higher speed.

The database used for playlists is in-memory and automatically created. It is destroyed when the
process exits.
"""
from __future__ import annotations
import json
import sqlite3
import threading
from collections.abc import Generator
from contextlib import contextmanager
from typing import NamedTuple, Optional, Union

HSVValues = dict[str, float]
# setting_value can be int, float, or an HSV triple
Value = Union[int, float, HSVValues]
# setting_name -> setting_value
Settings = dict[str, Value]


class PlaylistEntry(NamedTuple):
    """A show on the playlist, and the settings saved for that entry."""
    show: str
    settings: Settings


# An in-memory database belongs to one connection, so every thread shares this one and takes the lock to use it.
_connection: Optional[sqlite3.Connection] = None
_lock = threading.Lock()


@contextmanager
def _transaction() -> Generator[sqlite3.Connection, None, None]:
    """
    Gives one thread at a time the database. Everything done inside is saved together, or not at all if it raises.

    Don't call another Playlist method inside, because it would wait for the same lock forever.
    """
    with _lock:
        if _connection is None:
            raise RuntimeError('Playlist.setup_database() must be called first')
        with _connection:
            yield _connection


class Playlist:
    """
    Controller to handle in-memory database lookups for playlists.

    This class and methods are thread-safe. Each method is one transaction, so a change that depends on what was read
    belongs in a single method.
    """

    @classmethod
    def setup_database(cls) -> None:
        """Needs to be called once to set up the database. Calling it again starts over with an empty playlist."""
        global _connection
        with _lock:
            if _connection is not None:
                _connection.close()
            _connection = sqlite3.connect(':memory:', check_same_thread=False)
            with _connection:
                # AUTOINCREMENT never reuses the id of a deleted entry. Otherwise a web page which hasn't refreshed could
                # change the wrong entry.
                _connection.execute('''CREATE TABLE Playlist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, show TEXT NOT NULL, settings TEXT)''')
                # 'playing' may be the id of a deleted entry. The playlist carries on from the entry after it.
                _connection.execute('CREATE TABLE Current (playing INTEGER)')
                _connection.execute('INSERT INTO Current VALUES (NULL)')

    def current_playlist(self) -> list[tuple[int, str]]:
        """
        Returns the current playlist of shows. [(id, show),...].
        Uses a list instead of dict to retain ordering.
        """
        with _transaction() as conn:
            return conn.execute('SELECT id, show FROM Playlist ORDER BY id').fetchall()

    def current_entry(self) -> Optional[int]:
        """
        Returns the entry_id of the playing show, or None.
        """
        with _transaction() as conn:
            return conn.execute('SELECT playing FROM Current').fetchone()[0]

    def next(self) -> Optional[PlaylistEntry]:
        """
        Gets the next entry from the playlist.

        Uses the 'Current' table to determine the next show on the playlist, and advances the Current show.
        If the Current show is NULL, selects the first item in the playlist.
        If the playlist is empty, returns None.
        """
        with _transaction() as conn:
            row = conn.execute('''SELECT id, show, settings FROM Playlist
                WHERE id > (SELECT IFNULL(playing, -1) FROM Current)
                ORDER BY id LIMIT 1''').fetchone()

            # Handle looping to the first show if we've reached the end of the playlist.
            if row is None:
                row = conn.execute('SELECT id, show, settings FROM Playlist ORDER BY id LIMIT 1').fetchone()

            return self._play(conn, row)

    def play(self, entry_id: int) -> Optional[PlaylistEntry]:
        """
        Gets the entry {entry_id} and makes it the Current show, so the playlist carries on from there.
        If the entry was deleted, changes nothing and returns None.
        """
        with _transaction() as conn:
            row = conn.execute('SELECT id, show, settings FROM Playlist WHERE id = (?)', (entry_id,)).fetchone()
            return self._play(conn, row)

    @staticmethod
    def _play(conn: sqlite3.Connection, row: Optional[tuple[int, str, Optional[str]]]) -> Optional[PlaylistEntry]:
        """Makes an (id, show, settings) row the Current show."""
        if row is None:
            return None
        (entry_id, show, settings) = row
        conn.execute('UPDATE Current SET playing = (?)', (entry_id,))
        return PlaylistEntry(show, _load_settings(settings))

    def append(self, show: str) -> int:
        """
        Appends a show to the playlist and returns the new entry_id.
        """
        with _transaction() as conn:
            return conn.execute('INSERT INTO Playlist (show) VALUES (?)', (show,)).lastrowid

    def delete(self, entry_id: int) -> None:
        """
        Deletes a show from the playlist.
        """
        with _transaction() as conn:
            conn.execute('DELETE FROM Playlist WHERE id = (?)', (entry_id,))

    def clear(self) -> None:
        """
        Clears the whole playlist.
        """
        with _transaction() as conn:
            conn.execute('DELETE FROM Playlist')
            conn.execute('UPDATE Current SET playing = NULL')

    def get_settings(self, entry_id: int) -> Settings:
        """
        Returns the settings for a playlist entry, if any. Raises KeyError if there is no such entry.
        """
        with _transaction() as conn:
            return self._get_settings(conn, entry_id)

    def update_settings(self, entry_id: int, changes: Settings) -> Settings:
        """
        Adds or replaces some settings of a playlist entry, keeps its others, and returns them all.
        Raises KeyError if there is no such entry.
        """
        with _transaction() as conn:
            settings = self._get_settings(conn, entry_id) | changes
            conn.execute('UPDATE Playlist SET settings = (?) WHERE id = (?)', (json.dumps(settings), entry_id))
            return settings

    @staticmethod
    def _get_settings(conn: sqlite3.Connection, entry_id: int) -> Settings:
        row = conn.execute('SELECT settings FROM Playlist WHERE id = (?)', (entry_id,)).fetchone()
        if row is None:
            raise KeyError(entry_id)
        return _load_settings(row[0])


def _load_settings(data: Optional[str]) -> Settings:
    return {} if data is None else json.loads(data)
