"""
Pyramid represents the whole pyramid.

Each show is given the pyramid in its constructor. From there, the show selects
what "grid" of cells it wants to operate on. That could a panel (copied), a face (copied),
or each literal face or panel.

# To access a side of the pyramid, which is mirrored on the other side
grid = pyramid.face

# To access a single panel, with is mirrored on every other panel
grid = pyramid.panel

# Or, it can access the literal first face, with no data mirrored
first_face = pyramid.faces[0]
# Then access the first actual triangle panel on the first face, again with no data mirrored
first_panel = first_face.panels[0]
"""

from collections.abc import Iterable, Iterator

from ..model import DisplayColor, Model
from .cell import Cell, Direction, Orientation
from .face import FULL_FACE_SPEC, Face
from .geom import Address, Coordinate, Universe
from .grid import BLACK, Grid, Pixel, Selector


class Pyramid:
    """
    Pyramid represents the whole pyramid.

    Each show is given the pyramid in its constructor.
    The show can access whichever view of the pyramid they like:
    - an individual panel, where the image will be replicated on every panel of every face
    - a face (side) of the pyramid, where the image will be mirrored on the other side

    # To access a side of the pyramid, which is copied to the other side
    grid = pyramid.face

    # To access a single panel, with the data copied to every other panel
    grid = pyramid.panel

    # To access the first face, with no data copied
    first_face = pyramid.faces[0]
    # Then access the first actual triangle panel on the first face
    first_panel = first_face.panels[0]
    """

    faces: list[Face]

    # synthesized grids
    panel: Grid
    face: Grid

    @classmethod
    def build_single(cls, model: Model, start: Address = Address(Universe(1, 1), 4)) -> Pyramid:
        """Builds Pyramid with a single, repeated panel."""
        face = Face.build(model, [[0]], start)
        return cls([face])

    @classmethod
    def build(cls, model: Model, start: Address = Address(Universe(1, 1), 4)) -> Pyramid:
        """Builds Pyramid for the art car."""
        left_face = Face.build(model, FULL_FACE_SPEC, start)
        right_face = Face.build(model, FULL_FACE_SPEC, left_face.next_address)
        back_face = Face.build(model, [[0]], right_face.next_address)

        return cls([left_face, right_face, back_face])

    def __init__(self, faces: Iterable[Face]):
        # faces: [left, right, back] on art car

        self.faces = list(faces)

        # Special case for using one mirrored panel, not on the art car.
        if len(self.faces) == 1:
            self.panel = PanelReplicator(self.faces)
            self.face = self.faces[0]
            return

        if len(self.faces) != 3:
            raise ValueError("don't you know a Pyramid has three sides")

        self.panel = PanelReplicator(self.faces)
        self.face = FaceMirror(self.faces[:2])

    @property
    def _model(self) -> Model:
        # there should only really be one model
        return self.faces[0].model

    @property
    def cells(self) -> list[Cell]:
        cells = []
        for face in self.faces:
            cells.extend(face.cells)
        return cells

    @property
    def brightness(self) -> float:
        """
        Getter for current brightness scale [0,1].
        """
        return self._model.brightness

    @brightness.setter
    def brightness(self, value: float):
        """
        Setter for current brightness scale [0,1].
        """
        if value < 0.0:
            self._model.brightness = 0.0
        elif value > 1.0:
            self._model.brightness = 1.0
        else:
            self._model.brightness = value

    def go(self):
        self._model.go()

    def clear(self, color: DisplayColor = BLACK):
        """Set every cell of every face to one color, black by default, and send it."""
        for face in self.faces:
            face.clear(color)
        self.go()


class PanelReplicator(Grid):
    """
    Exposes a single panel as a grid, and replicates pixels on every panel of every face.

    The picture turns with the panel, so it is upside down on a panel that points down.

    This is used in Pyramid and isn't expected to be used elsewhere.
    """

    faces: list[Face]

    _exemplar_face: Face

    def __init__(self, faces: Iterable[Face]):
        self.faces = list(faces)
        if not self.faces:
            raise ValueError('no faces provided to PanelReplicator')

        # Coordinates on this panel are also its coordinates on the face, which makes it a simple one to copy from.
        self._exemplar_face = self.faces[0]
        exemplar_panel = min(self._exemplar_face.panels, key=lambda panel: panel.corner)
        if exemplar_panel.corner != Coordinate(0, 0):
            raise ValueError('The first face must have a panel whose corner is <0, 0>')

        self.model = self._exemplar_face.model
        self.geom = exemplar_panel.geom

        self._cells = [cell for cell in self._exemplar_face.cells if cell.coordinate in self.geom]

    @property
    def cells(self) -> list[Cell]:
        return list(self._cells)

    def _cell(self, coordinate: Coordinate) -> Cell | None:
        if coordinate not in self.geom:
            return None

        return self._exemplar_face._cell(coordinate)

    def pixels(self, sel: Selector, direction: Direction = Direction.NATURAL) -> Iterator[Pixel]:
        for cell in self.select(sel):
            coord = cell.coordinate

            for face in self.faces:
                for panel in face.panels:
                    # left to right on the picture is right to left on a panel that is upside down
                    points_up = panel.orientation is Orientation.POINT_UP
                    panel_direction = direction if points_up else direction.invert()
                    yield from face.pixels(panel.on_face(coord), panel_direction)


class FaceReplicator(Grid):
    """
    Treats any number of identically-sized faces as one.

    This is used in Pyramid and isn't expected to be used elsewhere.
    """

    primary: Face
    replicas: list[Face]

    def __init__(self, faces: Iterable[Face]):
        face_list = list(faces)

        if len({face.geom.rows for face in face_list}) != 1:
            raise ValueError('each replicated Face must have the same geometry')

        self.primary = face_list[0]
        self.replicas = face_list[1:]

    @property
    def geom(self):
        return self.primary.geom

    @property
    def model(self) -> Model:
        return self.primary.model

    @property
    def cells(self) -> list[Cell]:
        return self.primary.cells

    def _cell(self, coordinate: Coordinate) -> Cell | None:
        return self.primary._cell(coordinate)


class FaceMirror(FaceReplicator):
    """
    Flips the x-coordinate and pixel enumeration direction on all mirror faces.

    This is used in Pyramid and isn't expected to be used elsewhere.
    """

    def pixels(self, sel: Selector, direction: Direction = Direction.NATURAL) -> Iterator[Pixel]:
        for cell in self.primary.select(sel):
            yield from self.primary.pixels(cell, direction)

            mirror_coord = Coordinate(self.geom.width - cell.x - 1, cell.y)
            for face in self.replicas:
                yield from face.pixels(mirror_coord, direction.invert())
