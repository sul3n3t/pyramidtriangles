# AGENTS.md

Python software that runs light shows on triangular RGBW LED panels. It draws frames and sends them to the panels over
sACN (DMX over ethernet), or to a simulator. A small web page picks shows, edits the playlist, and changes settings.

## Status and direction

- The project is being stabilized. Tests and documentation come before new features.
- It began as a fork of another LED art project (the BAAAHS panel controller) and kept much of its structure and many of
  its quirks. Those are history, not requirements. Don't preserve or copy an odd pattern because it is already here.
- The web page is the only way to control the lights while the program runs.

## Commands

Use [uv](https://docs.astral.sh/uv/). It installs Python 3.15 too. `sacn` is held at 1.6.0 on purpose. The reason is in
`pyproject.toml`.

```sh
./build.sh                                            # installs uv if needed, then Python and the dependencies
uv run python -m pytest tests/                        # all tests, about 20 seconds, no hardware or simulator needed
uv run python -m pytest tests/ -k Warp                # one show
uv run ruff check --fix                               # lint, and fix what can be fixed safely
uv run ruff format                                    # format
uv run python go_tri.py --list                        # list the shows
uv run python -m pyramidtriangles.preview Warp        # draw a show into previews/Warp.gif, without the simulator
uv run python -m pyramidtriangles.patterns make out/  # make random designs, see "New designs" below
uv run python -X dev go_tri.py --simulator Warp       # run one show, needs the simulator to be running already
```

- The simulator is a [Processing](https://processing.org) sketch, `Simulators/TriangleSimulator/TriangleSimulator.pde`.
  It listens on port 4444. The web page is at http://localhost:9990.
- Without `--simulator`, `go_tri.py` sends to real panels. It needs an address on `192.168.0.*`, or `--bind`.
- `--fps` limits how often frames are sent to real panels. The controller has its own, lower limit by default. See
  "Frame rate" in `README.md`. The fast shows, Strobe and CenterColors, are meant to go as fast as the hardware allows,
  so don't slow them down to fit the limit.
- `launch` starts the program on the Raspberry Pi. Its paths are specific to that machine. It uses `.venv` directly,
  because `uv run` may need the internet. It passes its options on to `go_tri.py`.
- The web page source is `js/src` (Svelte). `npm run build` in `js/` writes `js/build`, which is committed
  because Python serves it. Rebuild and commit it when you change `js/src`. `js/README.md` describes the page, its
  endpoints and how to build it, which needs Node 22.13 or newer.
- API docs are generated from docstrings and published to the `gh-pages` branch after each merge. Don't edit them by hand.

## Pull requests

- The default branch only accepts pull requests, and the `test` check (`.github/workflows/python-ci.yml`) must pass.
- That check also runs Ruff's linter and formatter, and fails if either finds something. Run both before you push.
- The rule looks for that name. If you rename the `test` job, update the repository's ruleset too.
- A workflow job that installs packages or runs this repository's code gets a read-only token. Do anything that needs to
  write in a separate job, as `python-docs.yml` does.
- In workflows, pin every GitHub Action to a full commit digest, never a tag or branch, and put the version in a comment:
  `uses: actions/checkout@<40-character digest>  # v7.0.1`. Look the digest up with `git ls-remote --tags`. If a tag has
  a second line ending in `^{}`, use that one, because it is the commit.
- Both workflows install through `.github/actions/install`, which caches uv's downloads until `uv.lock`,
  `pyproject.toml` or the runner image changes. To rule out a bad cache, delete it under
  Actions > Caches and run the job again.
- That action pins uv by version and checksum. Change both together.
- After you change the dependencies in `pyproject.toml`, run `uv lock` and commit `uv.lock`. The build fails if they
  don't match.
- The `web-page` job runs `npm run check`, `npm run lint` and `npm run format:check` in `js/`. It also rebuilds `js/build`
  and fails if it differs from what is committed. The ruleset doesn't require this job.
- A pull request that adds a show must preview it. Commit a GIF from `pyramidtriangles.preview`, and put it in the
  description by its `raw.githubusercontent.com` address, with the commit in it so that it keeps working after the merge.
  If the show needs much longer than 8 seconds to get anywhere, add it to `SPEEDS` in that file.
- When you commit a generated file, mark it as `linguist-generated` in `.gitattributes`.

## How it fits together

`go_tri.py` starts two things that communicate through queues:

1. `ShowRunner` (`show_runner.py`), a thread that owns the running show. Each loop, it asks the show for a frame, sends
   it, and waits for the rest of the delay that the show yielded. Drawing time counts as part of the delay. It handles
   commands as they arrive during that wait, so a new show starts right away. A changed setting is drawn with the next
   frame. To stop the thread, call `ShowRunner.stop()`, because setting the shutdown event doesn't end a wait.
   `ShowPicker` (`show_picker.py`) decides which show is next.
2. `Web` (`web/web.py`), a CherryPy server. It puts command objects such as `RunShowCmd` on `command_queue`, and reads
   `Status` objects from `status_queue`. Both are defined in `messages.py`. It never touches the show directly.

| Path (in `pyramidtriangles/`) | Purpose |
| --- | --- |
| `shows/` | One file per show. `shows/__init__.py` has the `Show` base class and the registry |
| `knobs.py` | Settings of a show that can be changed from the web page while it runs |
| `grid/` | Cells, panels, faces, coordinates, and selectors such as `inset` and `hexagon` |
| `model/` | Outputs: `sacn_model.py` (hardware), `simulator.py`, `null.py` (nothing) |
| `patterns/` | Shapes, movements and palettes to combine into new designs, and tools for judging them |
| `playlist.py` | Playlist in an in-memory SQLite database, which is lost on exit |
| `color.py` | The main color type. `HSV(...)` and `RGB(...)` create a `Color` |
| `ponzicolor/`, `randomcolor.py` | A second color library, and a random color generator. Few shows use them |
| `dudek/` | Older geometry and color helpers, still used by several shows. Prefer `grid/` in new code |

Behavior to rely on:

- A show that raises an error is logged and replaced by the next one. The lights must never stop because of one show.
- A command that raises an error is logged and skipped. The running show carries on.
- The shows named on the command line play first, once each. After them, the next show comes from the playlist, or is
  random if the playlist is empty.
- Every thread shares one SQLite connection behind a lock, and each `Playlist` method is one transaction. To change
  something based on what you read, add a method that does both, rather than calling two.
- A show from the playlist starts with the settings saved on its entry. Changing them while it runs takes effect the
  next time that entry starts.

## New designs

`pyramidtriangles/patterns/` keeps shapes, movements and palettes that can be reused, and combines them at random.

1. `python -m pyramidtriangles.patterns make DIRECTORY --first-seed N` makes designs, and drops those that are plainly too
   fast, too slow, too empty or too repetitive. The limits are in `measure.py`. Use seeds that no earlier run used, because
   a design is named after its seed.
2. The agent in `.claude/agents/show-critic.md` looks at pictures of the rest, scores them, and approves a few. Among
   designs that are nearly the same, it picks a favorite.
3. `python -m pyramidtriangles.patterns finish DIRECTORY` checks its reviews and writes `approved.json` and GIFs.

When the artist judges a design or a show, add the verdict to the table in the agent's file. Designs are not shows. For
each one that the artist likes, copy its entry from `approved.json` into a show that subclasses `PatternShow` in
`shows/_pattern.py`. Such a show changes when its shape, its movement or `random_options` change, so draw the previews
again after editing those, and compare. Some shapes are defined in the file of the show that they come from, such as
`leaf()` in `shows/hemp_leaf.py`. Editing one changes that show and every pattern that uses the shape.

## Writing a show

```python
from ..color import HSV
from ..grid import Pyramid, inset
from . import HSVKnob, Show


class Example(Show):
    @staticmethod
    def description() -> str:
        return 'Triangles shrink toward the middle'  # the web page shows this

    def __init__(self, pyramid: Pyramid):
        self.grid = pyramid.panel
        self.knobs.register('Color', HSVKnob(default=HSV(0.5, 1.0, 1.0)))

    def next_frame(self):
        while True:
            for distance in range(4):
                self.grid.clear()
                self.grid.set(inset(distance), self.knobs['Color'])
                yield 0.2  # seconds until the next frame
```

- Put it in a new file in `shows/`. Subclassing `Show` registers it, and the tests then run it automatically.
- `Show, disable=True` hides a show. `Show, debug=True` keeps it out of the random rotation.
- To draw every cell from the time alone, subclass `MotifShow` in `shows/_motif.py` and write `draw(time)`. It finds how
  far each cell is from the three edges, and adds a speed knob. A file whose name starts with `_` isn't loaded as a show.
- `next_frame` must yield a delay above zero. Zero or `None` means that the show is finished. Never call `time.sleep`.
- A frame is sent when the show yields. `grid.clear()` only draws, so clear and redraw freely. Calling `grid.go()` before
  the frame is finished shows a half-drawn picture.
- `pyramid.panel` repeats on every panel, upside down on the ones that point down. `pyramid.face` covers one side and is
  mirrored to the other. A large face has a lot of empty space, including the whole top third.
- `Coordinate(x, y)` counts from the bottom left. `Position(row, col)` counts from the top.
- In `HSV`, a float hue is 0.0 to 1.0, but an int hue is in degrees. `HSV(1, 1, 1)` is one degree, not a full turn.
- `Color` is mutable. Use `.copy()` before changing one that is shared, such as a knob value.

## Style

Ruff's rules are in `pyproject.toml`, each with a comment on what it is for. The web page has its own checks, described in
`js/README.md`.

- Prefer fixing the code to silencing a rule. If a rule is wrong in one place, use `# noqa: <code> - <reason>`. If it is
  usually wrong here, add it to `ignore` with the reason.
- When the layout of a table means something, such as one line for each row of cells, put it between `# fmt: off` and
  `# fmt: on` so that the formatter leaves it alone.
- Use f-strings in log messages too.
- `--unsafe-fixes` can change what the code does. If you use it, review the result and check that shows still
  draw the same.

## Tests

- Fixtures are in `tests/conftest.py`. `pyramid` is one panel and `full_pyramid` is all seven. Both use a model that
  records DMX values and rejects bad colors and addresses.
- Add a test with every bug fix, and check that it fails without the fix.
- Tests must not need hardware or the internet, and should not sleep for long. Shows are generators, so step them.
- Add `-n auto` to run all tests in parallel, as CI does. Tests must not share ports or files, or depend on other tests.
  Web tests get a free port from `tests/web_case.py`. For a single show, leave it out, because starting the workers is slower.
- `tests/test_web_page.py` uses the built web page in a browser. It needs Chrome, or Playwright's Chromium
  (`uv run playwright install chromium`). Without either it is skipped, except in CI, where it fails.
- An `xfail` test marks a known bug. Remove the mark when you fix the bug.

## Known gaps

Confirm these before relying on them, and delete each one when it is fixed.

- `go_tri.py` always uses `Pyramid.build_single`, which is one panel's data. The full `Pyramid.build` has seven panels. It
  gives them DMX universes in order: left face, right face, back. A large face goes bottom left, bottom right, then the
  panel above them, which points down. A photo of one lit face agrees with that, but it hasn't been tried on the real panels.
- The geometry of a face packs the panels edge to edge, but the real frame leaves gaps. In a photo, the two bottom panels
  are about 1.5 panel widths apart, not 1. A shape that crosses from one panel to another is a few cells out of line.
- `Tendrils` stays dark on seven panels, because its size is written for one.
- The back panel of the full pyramid stays dark in shows that use `pyramid.face`, which covers only the two large faces.
