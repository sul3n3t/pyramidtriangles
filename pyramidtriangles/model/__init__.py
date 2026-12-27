"""
This package contains the models that a grid can draw on, for the real lights and for the simulator.

The grid says what it needs from a model, in `grid/model.py`. Models import the grid, and the grid doesn't import them.
"""

from ..color import DisplayColor
from ..grid.model import Model, Run
