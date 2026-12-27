"""
Parts to build new patterns from, and tools to try them out.

A design is a shape, a movement, a palette and a way to paint, picked at random:

- `shapes` divides the panel into pieces, such as hexagons or stars.
- `movements` says how brightly each cell is lit over time.
- `palettes` has the colors.
- `design` puts them together, and draws a design as a show.
- `measure` puts numbers on how a pattern moves and looks, and on how alike two patterns are.

`python -m pyramidtriangles.patterns` makes designs and prepares them for the critic, `.claude/agents/show-critic.md`.
"""
