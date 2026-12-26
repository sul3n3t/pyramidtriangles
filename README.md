# Pyramid Triangles

Codebase to drive pyramid triangle art.

[AGENTS.md](AGENTS.md) describes how the code fits together, how to write and test a show, and what is known to be broken.

## Requirements

* Python 3.15
* [Poetry](https://python-poetry.org) 1.8 or newer
* [Processing 2.2.1+](https://www.processing.org) (for simulator only)

## Getting Started

First, check out the repository:

    git clone git@github.com:sul3n3t/pyramidtriangles.git

If your system doesn't have Python 3.15, a current version of [uv](https://docs.astral.sh/uv/) can install it, and
Poetry too. From the repository's directory:

```sh
uv python install 3.15
uv tool install poetry
export PATH="$HOME/.local/bin:$PATH"  # where uv puts Poetry
poetry env use "$(uv python find 3.15)"
```

Then install the dependencies. Poetry puts them in a virtualenv:

```sh
./build.sh
```

On a Raspberry Pi, use a 64-bit system with glibc 2.39 or newer (`ldd --version` shows it). Otherwise Poetry has to compile
numpy (on 32-bit systems) or orjson (with an older glibc, and it needs Rust). The `launch` script gets Python from pyenv,
so install 3.15 there and select it before running `./build.sh`:

```sh
pyenv install 3.15
pyenv local 3.15
```

The simulator lives in the `Simulators/TriangleSimulator/` directory.  Open the file `TriangleSimulator.pde` in
Processing, and run it.

To start the lighting software talking to the simulator:

    poetry run python -X dev go_tri.py --simulator

You can also specify which show to run by using the name of the show:

    poetry run python -X dev go_tri.py --simulator UpDown

You can also choose which show is running through the web interface:

[http://localhost:9990/](http://localhost:9990/)

## Writing Shows

See [AGENTS.md](AGENTS.md#writing-a-show) and the existing shows in `pyramidtriangles/shows/`.

## Running the tests

    poetry run python -m pytest tests/

## Hardware Support

The software sends sACN (DMX over ethernet) by multicast, straight to the LED controllers. Nothing else has to run in
between. The panels were driven with a DMXking LeDMX4 PRO.

1. Put the controller and the computer on the same network. The controller was set up for `192.168.0.*`, with netmask
   `255.255.255.0` and gateway `192.168.0.254`.
2. Power the controller on, and ping it to check that the computer can reach it.
3. In the controller's own configuration tool, set it to receive sACN. One panel uses DMX universes 1 to 11.
4. Start the software, without `--simulator`:

       poetry run python go_tri.py

5. Choose shows at [http://localhost:9990/](http://localhost:9990/).

The computer's address is found automatically if it starts with `192.168.0` and that network has a gateway. Otherwise,
pass it with `--bind`:

    poetry run python go_tri.py --bind 192.168.0.2

## Generate python documentation

```sh
poetry run pdoc --html --skip-errors --force --output-dir /tmp/docs pyramidtriangles
```

## History

Credit to Mostly Greg Brown, and a bit to JEM for writing the original codebase on which we are building.  That was
the [BAAAHS panel controlling s/w](https://bitbucket.org/grgbrn/baaahs2014/src/default/)
