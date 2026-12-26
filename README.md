# Pyramid Triangles

Codebase to drive pyramid triangle art.

[AGENTS.md](AGENTS.md) describes how the code fits together, how to write and test a show, and what is known to be broken.

## Requirements

* [Python 3](https://www.python.org)

# Install Python 3 (any method will do)

On Apple, with [Homebrew](https://brew.sh/)

```sh
brew install python
export PATH="$(brew --prefix python)/libexec/bin:${PATH}"
```

... or on Linux

```sh
sudo apt install python3.9
```

# Install poetry and dependencies

The build script will install Poetry if needed. Poetry will then download python dependencies. It will create a virtualenv if you're not already using one, which is great.
```sh
./build.sh
```

* [Processing 2.2.1+](https://www.processing.org) (for simulator only)

## Getting Started

First, check out the repository:

    git clone git@github.com:sul3n3t/pyramidtriangles.git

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

The software sends sACN (DMX over ethernet) straight to the LED controllers, so OLA is no longer needed. The computer must
be on the same network as the controllers. An address starting with `192.168.0` is found automatically. For any other,
use `--bind`:

    poetry run python go_tri.py --bind 192.168.0.2

## Generate python documentation

```sh
rm -r docs && \
SETUPTOOLS_USE_DISTUTILS=stdlib poetry run pdoc --html --skip-errors --output-dir docs/ pyramidtriangles && \
mv docs/pyramidtriangles/* docs/ && \
rmdir docs/pyramidtriangles
```

## History

Credit to Mostly Greg Brown, and a bit to JEM for writing the original codebase on which we are building.  That was
the [BAAAHS panel controlling s/w](https://bitbucket.org/grgbrn/baaahs2014/src/default/)

## Actually Running The Thing w/ DMXking LeDMX4pro

**Out of date:** these notes are from when the software used OLA. They are kept for the network and controller details.

-2)Connect your DMX4pro to a network that looks like it's configured network (console does not seem to be able to re-set the IP).  192.168.0.*, 255.255.255.0, 192.168.0.254
-1)Power the DMX4pro on
0) ping it to see if it is visible to your network
1) source your ve
2) start ola daemon ('olad').  This should start a server who has a UI you can access at localhost:9090
3)go to localhost:9090
4)click 'add universe', give it universe #0 and any name you like.
5)Add the 'Device' ArtNet [IP] Artnet Universe 0:0:0 Direction  == OUTPUT
6) Save
7) from sourced ve, type python ./go_led.py
8)Open DMX4pro configuration tool.  You should be able to see the OLA artnet and the DMX4pro.
9)From localhost:9090 (OMG! There is a much better 'new ola UI' which you can access by clicking the tiny link to it at the bottom of this page that loads for localhost:9090), click on your universe.  The DMX Monitor tab shows you IRT what DMX is being sent. DMX Console lets you manually send DMX to every channel.
10) IF you have cherrypy installed, you can go to the simple web interface that should have started on localhost:9990. you can choose shows, set cycle interval,etc.
11) simulator possibly coming!
