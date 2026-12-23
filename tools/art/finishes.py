"""Named finishes and colours for baked outfits.

Call baked(g) first in a build function. Every tile keeps its usual name, and dye() may
lead a colour with another finish: dye(wool=("fur", 66, 57, 48)). paint() colours skin,
hair and eyes, on parts that use the PAINT tile.
"""

from geometry import SURFACES
import outfit_skin
import wardrobe

linear = wardrobe._linear
PAINT = "twill"
# A light, level spot in the twill tile. Width stays inside one thread.
TEXEL, SPAN = (.341064, .90625), .0016
TEXEL_RGB = (252, 244, 217)
TILES = {
    "wool": (143, 139, 129), "webbing": (149, 132, 102), "canvas": (157, 141, 111),
    "leather": (79, 53, 39), "tan": (100, 88, 70), "polymer": (54, 58, 57),
    "walnut": (136, 75, 40), "steel": (87, 97, 108), "brass": (191, 144, 78),
}


# Finish and colour of tiles that a faction leaves undyed.
PLAIN = {
    "wool": ("cotton", (143, 139, 129)), "twill": ("skin", (200, 150, 124)), "webbing": ("webbing", (149, 132, 102)),
    "canvas": ("canvas", (157, 141, 111)), "leather": ("leather", (79, 53, 39)), "glove": ("leather", (70, 60, 48)),
    "rubber": ("rubber", (38, 36, 34)), "lens": ("eye", (30, 34, 38)), "walnut": ("wood", (122, 78, 46)),
    "scarf": ("cotton", (120, 100, 80)), "steel": ("steel", (96, 98, 98)), "edge": ("steel", (140, 138, 132)),
    "polymer": ("rubber", (44, 44, 42)), "tan": ("paint", (92, 86, 62)), "brass": ("brass", (150, 116, 66)),
    "black": ("leather", (36, 32, 30)),
    "skin": ("skin", (190, 140, 112)), "hair": ("hair", (52, 42, 34)), "eye": ("eye", (200, 194, 184)),
}


class Finish(tuple):
    """Linear vertex dye that remembers its finish and sRGB colour for the texture bake."""
    kind, rgb = None, None
    # An optional painter returns the linear colour of every vertex.
    painter = None

    @classmethod
    def of(cls, values, kind, rgb):
        out = cls(values)
        out.kind, out.rgb = kind, tuple(rgb)
        return out


def dye(**targets):
    """Dye tiles toward an sRGB target. A leading word picks another finish."""
    out = {}
    for tile, target in targets.items():
        kind = target[0] if isinstance(target[0], str) else PLAIN[tile][0]
        rgb = target[-3:]
        base = TILES.get(tile) or PLAIN[tile][1]
        out[tile] = Finish.of((max(.02, min(1, linear(a) / linear(b))) for a, b in zip(rgb, base)), kind, rgb)
    return out


class Paint(Finish):
    """A dye that marks its mesh as flat paint."""


def paint(*rgb, kind='skin'):
    return Paint.of((max(.01, min(1, linear(to) / linear(base))) for to, base in zip(rgb, TEXEL_RGB)), kind, rgb)


def _round(mesh, kinds):
    """Shade skin without creases and let cloth turn further than hard parts do."""
    from math import radians
    soft = {"skin": radians(180), "face": radians(180), "hand": radians(180), "nail": radians(75), "eye": radians(180), "hair": radians(80), "fur": radians(100), "blanket": radians(80),
            "cotton": radians(66), "quilt": radians(66), "felt": radians(66),
            "shirt": radians(66), "camo": radians(66), "check": radians(66)}
    faces = {}
    for p in mesh.polygons:
        for key in p.edge_keys:
            faces.setdefault(key, []).append(p.normal)
    for edge in mesh.edges:
        limit = soft.get(kinds[edge.vertices[0]])
        if limit and edge.use_edge_sharp:
            a, b = faces[edge.key]
            edge.use_edge_sharp = a.angle(b, 0) > limit


def baked(g, tint=None):
    """Tag every part with its finish and colour for outfit_skin."""
    inner = g.bind

    def bind(group, name, rig, material):
        obj = inner(group, name, rig, material)
        kinds, tints = [], []
        for verts, _, _, surface, _, _, color in g.parts[group]:
            plain = PLAIN[SURFACES[surface]]
            kind = getattr(color, 'kind', None) or plain[0]
            rgb = [linear(c) for c in getattr(color, 'rgb', None) or plain[1]]
            kinds.extend([kind] * len(verts))
            painter = getattr(color, 'painter', None) or (color if callable(color) else None)
            for v in verts:
                if painter:
                    tints.append(tuple(min(1, c) for c in painter(*v)))  # A fourth value is hair density.
                    continue
                scale = tint(*v) if tint and group == 'Body' and kind == 'skin' else (1, 1, 1)
                tints.append(tuple(min(1, c * t) for c, t in zip(rgb, scale)))
        outfit_skin.tag(obj, kinds, tints)
        _round(obj.data, kinds)
        return obj

    g.bind = bind
