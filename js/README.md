# Web page

The page that controls the lights: it runs shows, edits the playlist and changes settings. Python serves it at
http://localhost:9990. It has no login, so anyone on the same network can use it.

It is a [Svelte](https://svelte.dev) 5 app, built by [Vite](https://vite.dev) and styled with
[Tailwind CSS](https://tailwindcss.com) 4. Svelte's [tutorial](https://svelte.dev/tutorial) is short and covers what is
used here. It needs a browser from 2023 or newer (Chrome 111, Safari 16.4, Firefox 128).

## Files

| Path | Purpose |
| --- | --- |
| `index.html` | The page, which loads `src/main.js` |
| `src/` | The source |
| `public/` | Files that are copied to the build unchanged |
| `build/` | Built from the above and committed, because Python serves it. Never edit it by hand |

| In `src/` | What it does |
| --- | --- |
| `App` | The layout. Starts the polling |
| `Status` | The header: the running show and its remaining time |
| `ShowSelector` | Every show, with buttons to run it now or add it to the playlist |
| `GlobalSettings`, `GlobalSetting` | Sliders for the brightness, how long each show runs, and the speed |
| `Playlist`, `PlaylistItem` | The playlist and its entries. Clicking an entry runs it. The gear opens its settings |
| `PlayingSettings` | "Now Playing", the settings of the running show. Hidden if it has none |
| `KnobList`, `ValueKnob`, `HSVKnob` | The settings of a show: a slider for each number, and a color picker for each color |
| `Panel`, `Slider`, `IconButton` | Building blocks for the others |
| `state.svelte.js` | The running show and the playlist, shared by all components |
| `api.js` | Sends requests |

## How it gets its data

The page polls. `state.svelte.js` asks for `/status` every 2 seconds and `/playlist` every second, so a change made in another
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
| `GET`, `POST /speed` `{value}` | 2 is twice as fast. The slider shows 200 |
| `GET /playlist` | `{playlist: [[entry_id, show]], playing: entry_id}` |
| `POST /playlist` `{show}` | Adds a show, and returns the new playlist |
| `PUT /playlist` `{entry_id}` | Runs an entry now |
| `DELETE /playlist` | Removes all entries |
| `GET`, `POST /playlist/entries/<id>` `{knob: value}` | The settings saved for an entry. `POST` changes only those it names |
| `DELETE /playlist/entries/<id>` | Removes an entry |
| `GET /show_knob/<show>` | The settings that a show has: `[{name, type, value: {default, min, max, step}}]`. In `/status`, `setting` has the value in use, if it was changed |
| `POST /show_knob` `{show, name, value}` | Changes the running show. Ignored if another show is running by then |

Things to know about settings:

- A show declares them in Python as knobs, and `type` is the name of the Python class. A new kind of knob needs a
  component with that name here, added to `KnobList`.
- Colors are `{h, s, v}`, each from 0 to 1. The browser's color picker uses RGB, so `HSVKnob` converts. The hue is `null`
  for black, white and grays.
- `ValueKnob` shows a knob that goes from 0 to 1 as a percentage.
- "Now Playing" changes the show that is running and is then forgotten. The gear on a playlist entry saves settings for
  the next time that the entry starts.
- Some shows pick a random default color each time. The color in the gear's dialog is then only an example, until you
  choose one.

## Changing it

It needs Node 24 or newer, or 22.13 or newer in the 22 series. From this directory:

```sh
npm ci
npm run dev
```

Start the program as usual too, and open the address that `npm run dev` prints. The page there updates when you save a
file, and gets its data from the running program at http://localhost:9990.

When you're done, check the page, build it, and commit `build/` with your change. CI runs the same checks, and also fails
if the build doesn't match the source.

```sh
npm run check   # svelte-check: wrong or missing props, unknown names, broken reactivity, unused CSS, accessibility
npm run lint    # ESLint: unused code, lists without a key, unsafe HTML
npm run format  # Prettier, which changes the files
npm run build
```

- `svelte-check` gets its types from `jsconfig.json` and how the code is used. A prop is required unless it has a default,
  so give optional ones a default. Where it can't work out a type, add a JSDoc comment such as
  `/** @type {HTMLDialogElement} */`.
- Prefer fixing the code to silencing a rule. If a rule is wrong in one place, use `svelte-ignore` or `eslint-disable`
  for that line, with the reason.
- TypeScript is only here for `svelte-check`. It is held at version 6 because `svelte-check` calls its support for
  version 7 experimental.

A new endpoint in Python also has to be listed in `vite.config.js`, or `npm run dev` can't reach it.

## Testing it

The tests are in `tests/test_web_page.py`, and run with the Python ones. They open the built page in a browser with the
real endpoints behind it, so rebuild the page first. From the repository's directory:

```sh
uv run playwright install chromium  # once, unless Chrome is installed
uv run python -m pytest tests/test_web_page.py
```

Without a browser, the tests are skipped, except in CI, where they fail.

What the tests know about the page's HTML is all in the `App` class at the top of the file.
