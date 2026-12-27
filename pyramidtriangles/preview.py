"""
Draws shows into animated GIFs, to see them without the panels or the simulator.

    uv run python -m pyramidtriangles.preview Cosmati Scales

This writes previews/Cosmati.gif and previews/Scales.gif. The colors are what the simulator shows. The lights look
different, because they also have a white LED and are blurred by the panel.
"""

import argparse
import random
from collections.abc import Callable, Iterable, Iterator
from math import ceil, sqrt
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw

from .grid import Address, Cell, Pyramid
from .model import DisplayColor, Run
from .shows import Show, load_shows

type RGBTuple = tuple[int, int, int]

BACKGROUND = (0, 0, 0)
LABEL_COLOR = (160, 160, 160)
CELL_WIDTH = 16  # pixels
CELL_HEIGHT = CELL_WIDTH * sqrt(3) / 2
MARGIN = 4  # pixels
SMOOTHING = 3  # draw this many times larger, then shrink, for smooth edges
GAP = 0.06  # part of a cell that is dark, so that neighbors can be told apart
SHORTEST_FRAME = 2  # hundredths of a second, most browsers slow down frames shorter than this

# Shows that need much longer than a preview to get anywhere. Their GIFs are sped up this many times, and say so.
SPEEDS = {
    'Circling': 4,
    'CycleHSV': 12,
    'LeftToRight': 8,
    'LeftToRightAndBack': 16,
    'MarchingHexes': 8,
    'Tendrils': 8,
    'TopDown': 2,
    'TwoHexes': 8,
}


class PanelModel:
    """Model that remembers the last color of each cell, and sends nothing."""

    def __init__(self):
        self.brightness = 1.0
        self.colors: dict[Cell, RGBTuple] = {}

    def activate(self, cells: Iterable[Cell]):
        self.colors = dict.fromkeys(cells, BACKGROUND)

    def stop(self):
        pass

    def set(self, cell: Cell, addr: Address, color: DisplayColor):
        self.colors[cell] = color.scale(self.brightness).rgb256

    def fill(self, runs: Iterable[Run], color: DisplayColor):
        rgb = color.scale(self.brightness).rgb256
        for run in runs:
            self.colors[run.cell] = rgb

    def go(self):
        pass


class Frame(NamedTuple):
    colors: dict[Cell, RGBTuple]
    delay: float  # seconds


def play(new_show: Callable[[Pyramid], Show], seconds: float, seed: int = 1) -> Iterator[Frame]:
    """
    Runs a show on one panel and returns its frames.

    `new_show` is usually the class of a show. The same seed always gives the same frames.
    """
    random.seed(seed)
    model = PanelModel()
    pyramid = Pyramid.build_single(model)
    model.activate(pyramid.cells)

    elapsed = 0.0
    for delay in new_show(pyramid).next_frame():
        yield Frame(model.colors.copy(), delay)
        elapsed += delay
        if round(elapsed, 6) >= seconds:  # rounded, because adding up delays leaves a tiny error
            return


def draw(colors: dict[Cell, RGBTuple]) -> Image.Image:
    """Draws one frame of a panel."""
    rows = next(iter(colors)).geom.rows
    size = (ceil(rows * CELL_WIDTH + 2 * MARGIN), ceil(rows * CELL_HEIGHT + 2 * MARGIN))
    image = Image.new('RGB', (size[0] * SMOOTHING, size[1] * SMOOTHING), BACKGROUND)
    canvas = ImageDraw.Draw(image)

    for cell, color in colors.items():
        row, column = cell.position
        middle = MARGIN + (rows + column - row) * CELL_WIDTH / 2
        top = MARGIN + row * CELL_HEIGHT
        tip, base = (top, top + CELL_HEIGHT) if cell.is_up else (top + CELL_HEIGHT, top)
        corners = [(middle, tip), (middle - CELL_WIDTH / 2, base), (middle + CELL_WIDTH / 2, base)]

        # Move each corner towards the center, which leaves a gap around the cell.
        center = (middle, (tip + 2 * base) / 3)
        canvas.polygon(
            [tuple((a + (b - a) * GAP) * SMOOTHING for a, b in zip(corner, center, strict=True)) for corner in corners],
            fill=color,
        )
    return image.resize(size, Image.Resampling.BOX)


def save_gif(frames: Iterable[Frame], path: Path, speed: int = 1):
    """Saves frames as a GIF that repeats forever, and plays `speed` times as fast as the show."""
    images, durations = [], []
    elapsed = 0.0
    shown = 0  # hundredths of a second, the only unit that a GIF has
    for colors, delay in frames:
        elapsed += delay / speed
        duration = round(elapsed * 100) - shown
        if duration < SHORTEST_FRAME:
            continue  # leave this frame out, and give its time to the next one
        image = draw(colors)
        if speed > 1:
            ImageDraw.Draw(image).text((MARGIN, MARGIN), f'{speed}x speed', fill=LABEL_COLOR)
        images.append(image)
        shown += duration
        durations.append(duration * 10)

    # All frames share one set of 256 colors. Separate ones would make the colors flicker.
    sample = images[:: ceil(len(images) / 24)]
    sheet = Image.new('RGB', (sample[0].width, sample[0].height * len(sample)))
    for i, image in enumerate(sample):
        sheet.paste(image, (0, i * image.height))
    palette = sheet.quantize(256)
    images = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in images]
    images[0].save(path, save_all=True, append_images=images[1:], duration=durations, loop=0, optimize=False)


def main():
    parser = argparse.ArgumentParser(description='Draws shows into animated GIFs.')
    parser.add_argument('shows', nargs='+', metavar='SHOW')
    parser.add_argument('--seconds', type=float, default=8.0, help='length of each GIF')
    parser.add_argument('--out', type=Path, default=Path('previews'), help='directory to write to')
    args = parser.parse_args()

    shows = dict(load_shows())
    if unknown := [name for name in args.shows if name not in shows]:
        parser.error(f'unknown shows: {", ".join(unknown)}')

    args.out.mkdir(parents=True, exist_ok=True)
    for name in args.shows:
        path = args.out / f'{name}.gif'
        speed = SPEEDS.get(name, 1)
        save_gif(play(shows[name], args.seconds * speed), path, speed)
        print(path)


if __name__ == '__main__':
    main()
