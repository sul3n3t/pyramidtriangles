"""
Parts to build new patterns from, and tools to try them out.

A design is a shape, a movement, a palette and a way to paint, picked at random:

- `spots` tells where each cell is, and `motifs` which piece of a classical motif it belongs to.
- `shapes` divides the panel into pieces, such as hexagons or stars.
- `movements` says how brightly each cell is lit over time.
- `palettes` has the colors.
- `design` puts them together. `DesignShow` in `shows/_pattern.py` draws a design as a show.
- `measure` puts numbers on how a pattern moves and looks, and on how alike two patterns are.

Shows build on these parts, so the parts never import a show. Only the tools do: `measure` and `workshop`.

`python -m pyramidtriangles.patterns` makes designs and prepares them for the critic, `.claude/agents/show-critic.md`.
"""
