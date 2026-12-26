# Web page

The page that controls the lights: it runs shows, edits the playlist and changes settings. Python serves it at
http://localhost:9990. It has no login, so anyone on the same network can use it.

It is a [Svelte](https://svelte.dev) 3 app, bundled by Rollup and styled with [Tailwind CSS](https://tailwindcss.com) 2.
The sliders and the settings dialog are from [Svelte Material UI](https://sveltematerialui.com), which gets its colors
from `src/theme/_smui-theme.scss`.

## Files

| Path | Purpose |
| --- | --- |
| `src/` | The source |
| `public/index.html` | The page that loads everything else |
| `public/build/` | Built from `src/` and committed, because Python serves it. Never edit it by hand |
| `public/global.css` | A copy of generated Tailwind 1 styles. The page loads it before the built styles, which repeat most of it |

| Component in `src/` | What it shows |
| --- | --- |
| `App` | The layout |
| `Status` | The header: the running show and its remaining time |
| `ShowSelector` | Every show, with buttons to run it now or add it to the playlist |
| `GlobalSettings` | `Brightness`, `ShowCycle` (how long each show runs) and `Speed` |
| `Playlist` | The playlist, with a `PlaylistItem` for each entry. Clicking an entry runs it. The gear opens its settings |
| `PlayingSettings` | "Now Playing", the settings of the running show. Hidden if it has none |
| `ValueKnob`, `HSVKnob` | One setting of a show: a slider for a number, or a color picker |
| `TailwindCss` | Only loads Tailwind |

## How it gets its data

The page polls. `stores.js` asks for `/status` every 2 seconds and `/playlist` every second, so a change made in another
browser shows up by itself. Between polls, the remaining time counts down in the page. The global settings and the
list of shows are read once, when the page loads.

These endpoints are in `pyramidtriangles/web/web.py`. Requests and responses are JSON.

| Endpoint | Used for |
| --- | --- |
| `GET /shows` | `{shows: [{name, description}]}` |
| `POST /shows` `{data: name}` | Runs a show now |
| `GET /status` | `{show, seconds_remaining, knobs, ...}`, or `null` before the first show |
| `GET`, `POST /brightness` `{value}` | 0 to 100 |
| `GET`, `POST /cycle_time` `{value}` | Seconds for each show |
| `GET`, `POST /speed` `{value}` | Multiplies the time between frames, so 2 is half as fast. The slider shows 200 |
| `GET /playlist` | `{playlist: [[entry_id, show]], playing: entry_id}` |
| `POST /playlist` `{show}` | Adds a show, and returns the new playlist |
| `PUT /playlist` `{entry_id}` | Runs an entry now |
| `DELETE /playlist` | Removes all entries |
| `GET`, `POST /playlist/entries/<id>` `{knob: value}` | The settings saved for an entry. `POST` changes only those it names |
| `DELETE /playlist/entries/<id>` | Removes an entry |
| `GET /show_knob/<show>` | The settings that a show has: `[{name, type, value: {default, min, max, step}}]` |
| `POST /show_knob` `{show, name, value}` | Changes the running show. Ignored if another show is running by then |

Things to know about settings:

- A show declares them in Python as knobs, and `type` is the name of the Python class. A new kind of knob needs a
  component here, and a branch in both `PlaylistItem` and `PlayingSettings`.
- Colors are `{h, s, v}`, each from 0 to 1. The browser's color picker uses RGB, so `HSVKnob` converts. The hue is `null`
  for black, white and grays.
- `ValueKnob` shows a knob that goes from 0 to 1 as 0 to 100, because the slider has trouble with small steps.
- "Now Playing" changes the show that is running and is then forgotten. The gear on a playlist entry saves settings for
  the next time that the entry starts.
- Some shows pick a random default color each time. The color in the gear's dialog is then only an example, until you
  choose one.

The page's known bugs are in [AGENTS.md](../AGENTS.md#known-gaps).

## Changing it

The build tools are old and need Node 14. `node-sass` doesn't install on current versions. With
[nvm](https://github.com/nvm-sh/nvm), from this directory:

```sh
nvm install 14
npm ci
npm run build
```

Commit `public/build` with your change. With no change to the source, this build gives exactly the committed files.

To rebuild whenever you save, start the program as usual, run `npm run dev`, and open http://localhost:9990. Reload the
page to see a change. The address that `npm run dev` prints serves the page without its data.

## Testing it

The tests are in `tests/test_web_page.py`, and run with the Python ones. They open the built page in a browser with the
real endpoints behind it, so rebuild the page first. From the repository's directory:

```sh
uv run playwright install chromium  # once, unless Chrome is installed
uv run python -m pytest tests/test_web_page.py
```

Without a browser, the tests are skipped, except in CI, where they fail.

What the tests know about the page's HTML is all in the `App` class at the top of the file.
