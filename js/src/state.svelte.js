import { request } from './api.js';

const STATUS_INTERVAL = 2000; // milliseconds
const PLAYLIST_INTERVAL = 1000;
const COUNTDOWN_INTERVAL = 500;

// The running show, updated by polling the server.
class Status {
  show = $state();
  started = $state(); // when it started. Tells apart two runs of the same show
  knobs = $state.raw([]);

  // The countdown goes on between updates.
  #seconds = $state(0);
  #updated = $state(0);
  #now = $state(0);
  secondsRemaining = $derived(Math.max(0, this.#seconds - Math.round((this.#now - this.#updated) / 1000)));

  async update() {
    const status = await request('GET', 'status');
    if (!status) return; // no show has started yet
    this.show = status.show;
    this.started = status.show_start_time;
    this.knobs = status.knobs;
    this.#seconds = status.seconds_remaining;
    this.#updated = this.#now = Date.now();
  }

  tick() {
    this.#now = Date.now();
  }
}

// The playlist, updated by polling the server and after each change made here.
class Playlist {
  entries = $state.raw([]); // [[entryId, show], ...]
  playing = $state(); // an entryId

  #set({ playlist, playing }) {
    this.entries = playlist;
    this.playing = playing;
  }

  async update() {
    this.#set(await request('GET', 'playlist'));
  }

  async add(show) {
    this.#set(await request('POST', 'playlist', { show }));
  }

  async play(entryId) {
    await request('PUT', 'playlist', { entry_id: entryId });
    this.playing = entryId;
  }

  async remove(entryId) {
    await request('DELETE', `playlist/entries/${entryId}`);
    await this.update();
  }

  async clear() {
    await request('DELETE', 'playlist');
    this.#set({ playlist: [], playing: undefined });
  }
}

export const status = new Status();
export const playlist = new Playlist();

// Keeps the state up to date, until the returned function is called.
export function startPolling() {
  const timers = [
    setInterval(() => status.update(), STATUS_INTERVAL),
    setInterval(() => status.tick(), COUNTDOWN_INTERVAL),
    setInterval(() => playlist.update(), PLAYLIST_INTERVAL),
  ];
  return () => timers.forEach(clearInterval);
}
