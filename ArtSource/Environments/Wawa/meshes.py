"""Shared Blender mesh finish for the Crash and Wawa kits."""
from math import radians

import numpy as np

SMOOTH = radians(38)


def one_sided(parts):
    """Surfaces found only on watertight primitives can use back-face culling."""
    seen = {}
    for part in parts.values():
        for slot, shell in zip(part["ids"], part["shell"], strict=True):
            key = part["slots"][slot]
            seen[key] = seen.get(key, True) and shell
    return {key for key, solid in seen.items() if solid}


def smooth(mesh):
    """Round curved panels while keeping corners sharper than 38 degrees crisp."""
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
    mesh.set_sharp_from_angle(angle=SMOOTH)
