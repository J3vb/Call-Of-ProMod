"""Primitive conventions shared by the editor, route tests and offline renderer."""

from math import isfinite


PALETTE = {
    "brick": "#a65a42", "brick_dark": "#753e34", "brick_pale": "#bc805d",
    "plaster": "#e6d5b6", "limestone": "#c7b9a2", "concrete": "#979386",
    "cobble": "#948b7d", "slate": "#434e58", "tile": "#a64830",
    "iron": "#28383b", "zinc": "#829192", "copper": "#589082",
    "timber": "#644437", "oak": "#b18455", "glass": "#365661",
    "teal": "#176860", "ochre": "#efaa37", "ivory": "#fff0cd",
    "water": "#345f62", "moss": "#667049", "leaf": "#586c39",
    "red": "#bf432d", "blue": "#245986", "lamp": "#ffda8b",
    "soil": "#594738", "grass": "#829451", "gravel": "#a89b86",
    "asphalt": "#6d7172",
}


class Kit:
    """Full extents around the pivot. Only unrotated boxes may block play."""

    def __init__(self):
        self.parts = []

    def _add(self, shape, name, center, size, material, rotation, solid):
        if not (name and material in PALETTE and min(size) > 0
                and all(map(isfinite, (*center, *size, *rotation)))):
            raise ValueError(f"Bad {name} geometry at {center}: {size}, {material}")
        if solid and (shape != "box" or any(rotation)):
            raise ValueError(f"Unsupported collision for {name}")
        self.parts.append(dict(name=name, shape=shape, center=list(center), size=list(size),
                               material=material, rotation=list(rotation), collision=solid))

    def box(self, name, x, y, z, w, d, h, material, rotation=(0, 0, 0), solid=False):
        self._add("box", name, (x, y, z), (w, d, h), material, rotation, solid)

    def cylinder(self, name, x, y, z, w, d, h, material, rotation=(0, 0, 0)):
        self._add("cylinder", name, (x, y, z), (w, d, h), material, rotation, False)

    def sphere(self, name, x, y, z, w, d, h, material, rotation=(0, 0, 0)):
        self._add("sphere", name, (x, y, z), (w, d, h), material, rotation, False)

    def block(self, name, x1, y1, x2, y2, height, material, base=0):
        """Solid wall, pier or floor within a plan rectangle."""
        self.box(name, (x1 + x2) / 2, (y1 + y2) / 2, base + height / 2,
                 x2 - x1, y2 - y1, height, material, solid=True)
