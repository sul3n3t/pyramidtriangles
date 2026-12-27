"""
Makes designs, prepares them for the critic, and collects the ones that it approves.

    uv run python -m pyramidtriangles.patterns make DIRECTORY --count 100   # designs that the critic should look at
    uv run python -m pyramidtriangles.patterns look DIRECTORY Warp Scales   # the same for existing shows
    uv run python -m pyramidtriangles.patterns finish DIRECTORY             # after the critic has written its reviews

`make` writes DIRECTORY/designs.json, and a sheet of pictures for each design that has no obvious problem. The critic
writes DIRECTORY/reviews.json. `finish` checks the reviews, stops if two approved designs are nearly the same, and
writes DIRECTORY/approved.json and a GIF of each approved design.
"""

import argparse
import json
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import combinations
from pathlib import Path
from typing import Any, NamedTuple

from PIL import Image, ImageDraw

from ..grid import Pyramid
from ..preview import draw, play, save_gif
from ..shows import Show, load_shows
from ..shows._pattern import DesignShow
from .design import Design, random_design
from .measure import SAMPLES_PER_SECOND, Film, Measurements, Signature, distance, measure, panel, record, signature

NEARLY_THE_SAME = 0.3  # largest `distance` between patterns that a person would take for variations of one idea

SCORES = ('interest', 'movement', 'shapes', 'color')  # each from 1 to 10
LOWEST_SCORE = 5  # a design with a score under this can't be approved
LOWEST_AVERAGE = 7

GIF_SECONDS = 20.0

COLUMNS = 8  # pictures in a row of a sheet
SPACINGS = (0.25, 0.6, 3.0)  # seconds between the pictures in each row
LABEL_HEIGHT = 16  # pixels


class Pattern(NamedTuple):
    """A design or an existing show, after it was measured."""

    name: str
    film: Film
    measurements: Measurements
    signature: Signature


def study(name: str, new_show: Callable[[Pyramid], Show]) -> Pattern:
    film = record(new_show)
    return Pattern(name, film, measure(film), signature(film))


def _study_design(design: Design) -> tuple[Design, Pattern]:
    return design, study(design.name, partial(DesignShow, design=design))


def _study_show(name: str) -> Pattern:
    return study(name, dict(load_shows())[name])


def save_sheet(pattern: Pattern, path: Path):
    """
    Saves pictures of a pattern for the critic.

    The pictures in the top row are close together, to see how it moves. Those in the bottom row are far apart, to see
    how it develops.
    """
    cells, _ = panel()
    rows = []
    for spacing in SPACINGS:
        samples = [round(i * spacing * SAMPLES_PER_SECOND) for i in range(COLUMNS)]
        pictures = [
            draw(
                {cell: tuple(round(c * 255) for c in color) for cell, color in zip(cells, pattern.film[i], strict=True)}
            )
            for i in samples
        ]
        rows.append((spacing, pictures))

    width, height = rows[0][1][0].size
    sheet = Image.new('RGB', (width * COLUMNS, (height + LABEL_HEIGHT) * len(rows)))
    canvas = ImageDraw.Draw(sheet)
    for row, (spacing, pictures) in enumerate(rows):
        top = row * (height + LABEL_HEIGHT)
        for column, picture in enumerate(pictures):
            canvas.text((column * width + 4, top + 2), f'{pattern.name}  {column * spacing:.2f} s', fill='white')
            sheet.paste(picture, (column * width, top + LABEL_HEIGHT))
    sheet.save(path)


def _write(path: Path, data: Any):
    path.write_text(json.dumps(data, indent=2) + '\n')


def _numbers(measurements: Measurements) -> dict[str, float]:
    return {name: round(value, 2) for name, value in measurements._asdict().items()}


def _entry(design: Design, pattern: Pattern, shows: list[Pattern]) -> dict[str, Any]:
    """Describes a design for the critic."""
    apart, nearest = min((distance(show.signature, pattern.signature), show.name) for show in shows)
    return {
        'design': design.to_json(),
        'measurements': _numbers(pattern.measurements),
        'nearest_show': {'name': nearest, 'distance': round(apart, 2)},
    }


def make(directory: Path, first_seed: int, count: int, earlier: Path | None = None):
    """
    Makes designs from consecutive seeds, and keeps those without an obvious problem.

    `earlier` is the approved.json of an earlier run. Its designs join this run with their reviews, so that new designs
    are compared with them too.
    """
    if (directory / 'designs.json').exists():
        raise SystemExit(f'{directory} already has designs, so pick another directory')
    seeds = range(first_seed, first_seed + count)
    approved = json.loads(earlier.read_text()) if earlier else []
    old_designs = [Design.from_json(item['design']) for item in approved]
    if taken := {design.name for design in old_designs} & {random_design(seed).name for seed in seeds}:
        raise SystemExit(f'the earlier run used some of these seeds, so pick others: {", ".join(sorted(taken))}')

    directory.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        shows = list(pool.map(_study_show, [name for name, _ in load_shows()]))
        old = list(pool.map(_study_design, old_designs))  # again, in case the library has changed
        new = list(pool.map(_study_design, map(random_design, seeds)))

    dropped = [
        {'name': design.name, 'problems': problems}
        for design, pattern in new
        if (problems := pattern.measurements.problems())
    ]
    kept = old + [(design, pattern) for design, pattern in new if not pattern.measurements.problems()]
    for design, pattern in kept:
        save_sheet(pattern, directory / f'{design.name}.png')

    if approved:
        _write(directory / 'reviews.json', {item['design']['name']: item['review'] for item in approved})
    _write(directory / 'designs.json', {'kept': [_entry(*item, shows) for item in kept], 'dropped': dropped})
    print(f'{count - len(dropped)} of {count} new designs are ready for the critic in {directory}')


def look(directory: Path, names: list[str]):
    """Prepares existing shows for the critic, to compare designs with or to learn from."""
    directory.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        for pattern in pool.map(_study_show, names):
            save_sheet(pattern, directory / f'{pattern.name}.png')
            print(pattern.name, json.dumps(_numbers(pattern.measurements)))


def check_review(name: str, review: Any) -> list[str]:
    """Lists what is wrong with a review."""
    if not isinstance(review, dict) or not isinstance(review.get('scores'), dict):
        return [f'{name}: needs "scores"']
    scores = [review['scores'].get(score) for score in SCORES]
    if not all(type(score) is int and 1 <= score <= 10 for score in scores):  # isinstance would accept True
        return [f'{name}: needs a whole number from 1 to 10 for each of {", ".join(SCORES)}']
    if not isinstance(review.get('approved'), bool):
        return [f'{name}: "approved" must be true or false']
    problems = []
    if not review.get('comment'):
        problems.append(f'{name}: needs a comment')
    if review['approved'] and not review.get('title'):
        problems.append(f'{name}: is approved without a title')
    if review['approved'] and min(scores) < LOWEST_SCORE:
        problems.append(f'{name}: is approved with a score under {LOWEST_SCORE}')
    if review['approved'] and sum(scores) / len(scores) < LOWEST_AVERAGE:
        problems.append(f'{name}: is approved with an average under {LOWEST_AVERAGE}')
    return problems


def finish(directory: Path):
    """Collects the approved designs, once every design has a review and none of them are nearly the same."""
    kept = {item['design']['name']: item for item in json.loads((directory / 'designs.json').read_text())['kept']}
    reviews = json.loads((directory / 'reviews.json').read_text())

    # Remove the results of an earlier try, so that a design that lost its approval doesn't stay behind.
    for old in ['approved.json', *(f'{name}.gif' for name in kept)]:
        (directory / old).unlink(missing_ok=True)

    problems = [f'{name}: has no review' for name in kept if name not in reviews]
    problems += [f'{name}: is not one of the designs' for name in reviews if name not in kept]
    for name, review in reviews.items():
        problems += check_review(name, review)

    approved = {}
    if not problems:
        names = [name for name, review in reviews.items() if review['approved']]
        for name in names:
            design = Design.from_json(kept[name]['design'])
            approved[name] = (design, study(name, partial(DesignShow, design=design)))
        for (first, (_, a)), (second, (_, b)) in combinations(approved.items(), 2):
            apart = distance(a.signature, b.signature)
            if apart < NEARLY_THE_SAME:
                problems.append(f'{first} and {second}: are nearly the same ({apart:.2f} apart), so pick a favorite')
    if problems:
        raise SystemExit('\n'.join(problems))

    results = [kept[name] | {'review': reviews[name]} for name in approved]
    results.sort(key=lambda item: -sum(item['review']['scores'].values()))
    _write(directory / 'approved.json', results)
    for name, (design, _) in approved.items():
        save_gif(play(partial(DesignShow, design=design), GIF_SECONDS), directory / f'{name}.gif')
    print(f'{len(approved)} approved designs in {directory / "approved.json"}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    make_parser = commands.add_parser('make', help='make designs for the critic')
    make_parser.add_argument('directory', type=Path)
    make_parser.add_argument('--count', type=int, default=100)
    make_parser.add_argument('--first-seed', type=int, default=0, help='use a new one to get new designs')
    make_parser.add_argument('--earlier', type=Path, help='approved.json of a run to compare with')
    look_parser = commands.add_parser('look', help='prepare existing shows for the critic')
    look_parser.add_argument('directory', type=Path)
    look_parser.add_argument('shows', nargs='+', metavar='SHOW')
    finish_parser = commands.add_parser('finish', help='collect the designs that the critic approved')
    finish_parser.add_argument('directory', type=Path)
    args = parser.parse_args()

    match args.command:
        case 'make':
            make(args.directory, args.first_seed, args.count, args.earlier)
        case 'look':
            if unknown := set(args.shows) - set(dict(load_shows())):
                parser.error(f'unknown shows: {", ".join(sorted(unknown))}')
            look(args.directory, args.shows)
        case 'finish':
            finish(args.directory)
