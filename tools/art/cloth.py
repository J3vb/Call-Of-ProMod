"""Continuous garment UVs and vertex shading for reusable clothing modules."""

from math import cos, sin, sqrt, tau

from mathutils import Vector
from mathutils.bvhtree import BVHTree

TEXTILES = {"wool", "twill", "canvas", "scarf", "glove", "leather", "webbing"}


def unwrap(vertices, n, offset):
    """Measure average arc lengths along and across the sewn panels."""
    points = [Vector(v) for v in vertices]
    rows = len(points) // n
    rings = [points[i*n:(i+1)*n] for i in range(rows)]
    # Rotate the longitudinal seam away from the front of the garment.
    seam = n // 2
    u, v = [0.0], [0.0]
    for j in range(seam, seam + n):
        length = sum((r[(j + 1) % n] - r[j % n]).length for r in rings) / rows
        u.append(u[-1] + max(.01, length))
    for a, b in zip(rings, rings[1:]):
        length = sum((p - q).length for p, q in zip(a, b)) / n
        v.append(v[-1] + max(.01, length))
    # Preserve the fabric aspect ratio and a consistent weave on small trims.
    scale = max(34, u[-1], v[-1])
    return offset, n, rows, [x / scale for x in u], [y / scale for y in v]


def panel_uv(face, layout):
    """Return coordinates for a side triangle. Planar caps use their own projection."""
    start, n, rows, u, v = layout
    indices = [divmod(loop.vert.index - start, n) for loop in face.loops]
    if max(i for i, j in indices) >= rows or len({i for i, j in indices}) != 2:
        return None
    cols = [(j - n // 2) % n for i, j in indices]
    if max(cols) - min(cols) > 1:
        cols = [c or n for c in cols]
    return [(u[c], v[i]) for (i, _), c in zip(indices, cols)]


def hemisphere(count):
    """Fixed cosine-weighted directions, independent of the animation or camera."""
    for i in range(count):
        r = sqrt((i + .5) / count)
        angle = tau * .618033989 * i
        yield Vector((r * cos(angle), r * sin(angle), sqrt(1 - r*r)))


def shade_folds(mesh, surfaces, dyes):
    """Bake only short-range cavity and handling wear within the same module."""
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices],
                                [p.vertices[:] for p in mesh.polygons], all_triangles=True)
    nearby = [[] for _ in mesh.vertices]
    for edge in mesh.edges:
        a, b = edge.vertices
        nearby[a].append(b)
        nearby[b].append(a)
    rays = list(hemisphere(24))
    up = Vector((0, 0, 1))
    colors = []
    for vert, surface, dye in zip(mesh.vertices, surfaces, dyes):
        p, normal = vert.co, vert.normal
        rotation = up.rotation_difference(normal)
        origin = p + .04 * normal
        shade = 0
        for direction in rays:
            distance = tree.ray_cast(origin, rotation @ direction, 3.8)[3]
            if distance is not None:
                shade += (1 - distance / 3.8) / len(rays)
        edges = nearby[vert.index]
        ridge = sum(normal.dot((p - mesh.vertices[i].co).normalized()) for i in edges) / len(edges)
        cloth = surface in TEXTILES
        # The lower legs receive a warmer wash of earth. Convex edges retain
        # more of the atlas colour than recessed folds under straps or cuffs.
        x, y, z = p
        patina = sin(.37*x + .25*y + .16*z) * sin(.27*y - .24*z) + .5 * sin(.74*x + .69*y)
        dirt = min(1, max(0, (52 - z) / 46 + .08 * patina))
        gain = .88 + (.33 * ridge + .075 * patina if cloth else .17 * ridge)
        gain *= 1 - .63 * shade
        colors.append(tuple(max(.15, min(1, gain * (1 - dirt * amount))) * tone
                            for amount, tone in zip((.10, .22, .31), dye)) + (1,))
    layer = mesh.color_attributes.new(name="FieldWear", type='FLOAT_COLOR', domain='CORNER')
    layer.data.foreach_set("color", [c for loop in mesh.loops for c in colors[loop.vertex_index]])
