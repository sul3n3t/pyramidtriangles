# Pyramid Triangles

Codebase to drive pyramid triangle art.

[AGENTS.md](AGENTS.md) describes how the code fits together, how to write and test a show, and what is known to be broken.

## Requirements

* [uv](https://docs.astral.sh/uv/), which installs Python 3.15 and the dependencies
* A C compiler, because the `netifaces` package has to be compiled
* [Processing 2.2.1+](https://www.processing.org) (for simulator only)

## Getting Started

First, check out the repository:

    git clone git@github.com:sul3n3t/pyramidtriangles.git

Then run this from the repository's directory. It installs uv if it is missing or too old, Python 3.15 if you don't have
it, and the dependencies in `.venv`:

```sh
./build.sh
```

If your shell can't find `uv` afterwards, open a new one. The installer puts it in `~/.local/bin`.

On a Raspberry Pi, use a 64-bit system with glibc 2.39 or newer (`ldd --version` shows it). Otherwise uv has to compile
numpy (on 32-bit systems) or orjson (with an older glibc, and it needs Rust).

The `launch` script starts the lights with what is in `.venv`, and never downloads anything. Run `./build.sh` with an
internet connection before the first launch, and again whenever `uv.lock` changes. Run it as the user that starts the
lights, not with `sudo`, because uv installs Python in that user's home folder.

The simulator lives in the `Simulators/TriangleSimulator/` directory.  Open the file `TriangleSimulator.pde` in
Processing, and run it.

To start the lighting software talking to the simulator:

    uv run python -X dev go_tri.py --simulator

You can also specify which shows to run first, by using their names:

    uv run python -X dev go_tri.py --simulator UpDown Warp

They play once, in that order. After that come the shows in the playlist, or random ones if it is empty.

You can also choose which show is running through the web interface:

[http://localhost:9990/](http://localhost:9990/)

## Writing Shows

See [AGENTS.md](AGENTS.md#writing-a-show) and the existing shows in `pyramidtriangles/shows/`.

## Running the tests and linter

    uv run python -m pytest tests/
    uv run ruff check --fix
    uv run ruff format

Pull requests must pass all three.

## Hardware Support

The software sends sACN (DMX over ethernet) by multicast, straight to the LED controllers. Nothing else has to run in
between. The panels were driven with a DMXking LeDMX4 PRO.

1. Put the controller and the computer on the same network. The controller was set up for `192.168.0.*`, with netmask
   `255.255.255.0` and gateway `192.168.0.254`.
2. Power the controller on, and ping it to check that the computer can reach it.
3. In the controller's own configuration tool, set it to receive sACN. One panel uses DMX universes 1 to 11. See
   [Controller settings](#controller-settings).
4. Start the software, without `--simulator`:

       uv run python go_tri.py

5. Choose shows at [http://localhost:9990/](http://localhost:9990/).

The computer's address is found automatically if it starts with `192.168.0` and that network has a gateway. Otherwise,
pass it with `--bind`:

    uv run python go_tri.py --bind 192.168.0.2

### Controller settings

These come from old notes, written when the panels were driven over ArtNet, with four universes. They haven't been checked
with sACN.

* Connect the controller to a single network, and turn off Wi-Fi on the computer. The results were wrong otherwise.
* On the **Port** page, choose **DMX OUT** and **LTP**. The notes had doubts about LTP.
* Give each of the four outputs its start universe, its chipset and its color order.
* Set each output's pixel count exactly. If it is wrong, the lights bleed over into the next universe.
* Click **Apply** after each change.

### Frame rate

The software sends up to 44 frames a second, which is about as fast as DMX can refresh a full universe. Change it with
`--fps`, from 1 to 100. Strobe draws 50 frames a second and CenterColors 100, so a lower limit skips some of their frames.
The `launch` script passes its options on, so this works on the Raspberry Pi too:

    ./launch --fps 60 Strobe

The controller has a limit of its own. The LeDMX4 PRO updates its pixels 30 times a second by default, whatever it
receives. To see more than that, raise **Update Rate** on the Settings tab of DMXking's eDMX Configuration utility. The
manual doesn't give a maximum for this model. Raising either limit has not been tried on the real lights yet.

To go back, set the controller's Update Rate to 30 and start the software with `--fps 30`.

**Strobe and other fast shows flash quickly enough to trigger seizures in people with photosensitive epilepsy.** Warn
anyone who can see the lights before you run them.

## Python documentation

The [API docs](https://sul3n3t.github.io/pyramidtriangles/) are published after each merge. To generate them locally:

```sh
uv run pdoc --html --skip-errors --force --output-dir /tmp/docs pyramidtriangles
```

## History

Credit to Mostly Greg Brown, and a bit to JEM for writing the original codebase on which we are building.  That was
the [BAAAHS panel controlling s/w](https://bitbucket.org/grgbrn/baaahs2014/src/default/)
