"""One baked texture set per outfit: unwrap, procedural finishes, colour, normal and ORM maps.

A faction opts in with SKIN = True and tags every part through finishes.py.
The five modules share one 2048 set, T_<Outfit>_BC/N/ORM, on the common M_Field parent.
"""

from pathlib import Path

import bpy
import numpy as np

ART = Path(__file__).resolve().parents[2] / "ArtSource"
MAPS = ("BC", "N", "ORM")
SIZE = 2048
KIND, TINT = "SkinKind", "SkinTint"
KINDS = ("cotton", "felt", "canvas", "webbing", "leather", "paint", "steel", "brass", "wood",
         "rubber", "skin", "hair", "eye", "fur", "blanket", "strap", "camo", "check", "quilt", "net", "shirt", "face", "hand", "nail")


def tag(obj, kinds, tints):
    """Store the finish of every vertex until the bake."""
    layer = obj.data.attributes.new(KIND, 'INT', 'POINT')
    layer.data.foreach_set("value", [KINDS.index(k) for k in kinds])
    layer = obj.data.attributes.new(TINT, 'FLOAT_COLOR', 'POINT')
    layer.data.foreach_set("color", [c for tint in tints for c in (*tint[:3], tint[3] if len(tint) > 3 else 0)])


class Nodes:
    """Terse arithmetic on shader sockets."""

    def __init__(self, material):
        material.use_nodes = True
        self.tree = material.node_tree
        self.tree.nodes.clear()
        self.cache = {}

    def add(self, kind, **values):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for key, value in values.items():
            setattr(node, key, value)
        return node

    def link(self, value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def math(self, op, a, b=0, c=0, clamp=False):
        node = self.add("Math", operation=op, use_clamp=clamp)
        for value, socket in zip((a, b, c), node.inputs):
            self.link(value, socket)
        return node.outputs[0]

    def mul(self, a, b):
        return self.math('MULTIPLY', a, b)

    def plus(self, a, b):
        return self.math('ADD', a, b)

    def fit(self, value, low, high, start=0, end=1):
        node = self.add("MapRange", interpolation_type='SMOOTHSTEP')
        for v, socket in zip((value, low, high, start, end), node.inputs):
            self.link(v, socket)
        return node.outputs[0]

    def blend(self, mode, share, a, b):
        node = self.add("Mix", data_type='RGBA', blend_type=mode, clamp_factor=True)
        self.link(share, node.inputs[0])
        self.link(a, node.inputs[6])
        self.link(b, node.inputs[7])
        return node.outputs[2]

    def gain(self, color, value):
        node = self.add("CombineXYZ")
        for socket in node.inputs:
            self.link(value, socket)
        return self.blend('MULTIPLY', 1, color, node.outputs[0])

    def position(self, stretch=(1, 1, 1)):
        if stretch not in self.cache:
            node = self.add("VectorMath", operation='MULTIPLY')
            self.link(self.add("NewGeometry").outputs["Position"], node.inputs[0])
            node.inputs[1].default_value = stretch
            self.cache[stretch] = node.outputs[0]
        return self.cache[stretch]

    def noise(self, scale, detail=3, rough=.55, bend=0, stretch=(1, 1, 1), kind='FBM'):
        node = self.add("TexNoise", noise_type=kind, normalize=True)
        self.link(self.position(stretch), node.inputs["Vector"])
        for key, value in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", bend)):
            node.inputs[key].default_value = value
        return node.outputs[0]

    def snapped(self, size, scale, shift=0):
        """Noise held constant over small blocks."""
        grid = self.add("VectorMath", operation='SNAP')
        moved = self.add("VectorMath", operation='ADD')
        self.link(self.position(), moved.inputs[0])
        moved.inputs[1].default_value = (shift,) * 3
        self.link(moved.outputs[0], grid.inputs[0])
        grid.inputs[1].default_value = (size,) * 3
        node = self.add("TexNoise", normalize=True)
        self.link(grid.outputs[0], node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = 4
        node.inputs["Roughness"].default_value = .75
        return node.outputs[0]

    def cells(self, scale):
        node = self.add("TexVoronoi", feature='DISTANCE_TO_EDGE')
        self.link(self.position(), node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        return node.outputs["Distance"]

    def occlusion(self, reach, inside=False):
        node = self.add("AmbientOcclusion", samples=8, inside=inside)
        node.inputs["Distance"].default_value = reach
        return node.outputs["AO"]

    def edges(self, reach):
        """Exposed corners. Thin sheets stay clean, unlike with inside occlusion."""
        node = self.add("VectorMath", operation='DOT_PRODUCT')
        bevel = self.add("Bevel", samples=8)
        bevel.inputs["Radius"].default_value = reach
        self.link(bevel.outputs[0], node.inputs[0])
        self.link(self.add("NewGeometry").outputs["Normal"], node.inputs[1])
        return self.mul(self.fit(node.outputs["Value"], .72, .97, 1, 0), self.fit(self.occlusion(.8), .4, .8))

    def crease(self, scale, bend, stretch=(1, 1, 1)):
        """Sharp valleys between soft cushions, like pressed or slept-in cloth."""
        n = self.noise(scale, 2, .5, bend, stretch)
        return self.fit(self.math('ABSOLUTE', self.plus(n, -.5)), 0, .16)


def _rgb(*srgb):
    c = np.array(srgb) / 255
    return (*np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4), 1)


def finish(n, kind, tint):
    """Return colour, roughness, metalness and height in centimetres for one finish."""
    broad = n.noise(.045, 3, .6, .6)
    cloud = n.noise(.22, 4, .65, .8)
    grain = n.noise(9, 2, .7)
    edge = n.mul(n.edges(.28), .5)
    height, metal, relief, groove = 0, 0, 0, 0
    pale = n.blend('MIX', .3, n.gain(tint, 1.55), _rgb(168, 154, 126))
    worn = n.blend('MIX', .22, n.gain(tint, 1.9), _rgb(150, 128, 98))
    if kind == "quilt":
        # Padding between stitched channels that run down the body and each leg.
        axis = n.add("SeparateXYZ")
        n.link(n.position(), axis.inputs[0])
        x, y, z = axis.outputs
        legs = n.math('LESS_THAN', z, 80)
        side = n.math('SUBTRACT', n.math('ABSOLUTE', y), 12)
        around = n.plus(n.mul(n.math('ARCTAN2', side, x), n.mul(legs, 8)),
                        n.mul(n.math('ARCTAN2', y, x), n.mul(n.math('SUBTRACT', 1, legs), 16)))
        step = n.math('PINGPONG', n.plus(around, n.mul(n.noise(.12), 1.6)), 2.2)
        relief, groove = n.mul(n.fit(step, 0, 1.1), .3), n.fit(step, .05, .5, 1, 0)
        kind = "felt"
    elif kind == "net":
        # Knotted string net drawn tight over the painted shell.
        axis = n.add("SeparateXYZ")
        n.link(n.position(), axis.inputs[0])
        x, y, z = axis.outputs
        x = n.plus(x, .7)
        reach = n.math('SQRT', n.plus(n.mul(x, x), n.mul(y, y)))
        along = n.plus(reach, n.mul(z, -.8))
        around = n.mul(n.math('ARCTAN2', y, x), 28 / 3.14159265)
        cord = 0
        for sign in (-1, 1):
            step = n.math('PINGPONG', n.plus(n.plus(around, n.mul(along, sign)), n.mul(n.noise(.35), 1.1)), 1)
            cord = n.math('MAXIMUM', cord, n.fit(step, .14, .34, 1, 0))
        color, rough, metal, height = finish(n, "paint", tint)
        string = n.gain(_rgb(74, 62, 42), n.fit(grain, .25, .75, .7, 1.3))
        return (n.blend('MIX', cord, color, string), n.math('MAXIMUM', rough, n.mul(cord, .92)),
                n.mul(metal, n.math('SUBTRACT', 1, cord)), n.plus(height, n.mul(cord, .16)))
    if kind == "camo":
        # Square blocks in four earth tones. Small specks break up the large fields.
        field = n.plus(n.mul(n.snapped(.55, .085), .62), n.mul(n.snapped(.55, .34), .38))
        patch = n.plus(n.mul(n.snapped(.55, .13, 40), .6), n.mul(n.snapped(.55, .42, 40), .4))
        tint = n.blend('MIX', n.math('GREATER_THAN', field, .515), tint, n.gain(tint, 1.42))
        tint = n.blend('MIX', n.math('GREATER_THAN', patch, .545), tint, n.blend('MULTIPLY', 1, tint, _rgb(210, 192, 164)))
        tint = n.blend('MIX', n.math('LESS_THAN', field, .435), tint, n.blend('MULTIPLY', 1, tint, _rgb(176, 148, 116)))
        kind = "shirt"
    elif kind == "check":
        # Woven red hooks on white, measured around the neck and along the cloth.
        axis = n.add("SeparateXYZ")
        n.link(n.position(), axis.inputs[0])
        x, y, z = axis.outputs
        around = n.plus(n.mul(n.math('ARCTAN2', y, x), 11), n.mul(n.noise(.35), 1.6))
        along = n.plus(z, n.mul(n.noise(.3, 2), 1.4))
        lines = 0
        for sign in (-1, 1):
            step = n.math('PINGPONG', n.plus(around, n.mul(along, sign)), .62)
            lines = n.math('MAXIMUM', lines, n.fit(step, .24, .33, 1, 0))
        # Every other crossing is left open, so the net reads as broken hooks.
        gap = n.math('PINGPONG', n.plus(n.mul(around, .5), along), .62)
        lines = n.mul(lines, n.fit(gap, .08, .16, .25, 1))
        tint, kind = n.blend('MIX', n.mul(lines, .96), tint, _rgb(140, 26, 28)), "shirt"
    if kind in ("cotton", "shirt", "felt", "canvas", "webbing", "blanket", "strap"):
        soft, fine, weight = {"cotton": (.34, .12, 1), "shirt": (.2, .07, .8), "felt": (.26, .06, .8), "canvas": (.16, .08, .8),
                              "webbing": (.02, .03, .5), "blanket": (.42, .1, .9), "strap": (.0, .02, .4)}[kind]
        bend = .35 if kind == "shirt" else 1
        folds = n.crease(.085, 1.5 * bend, (1, 1, .8))
        small = n.crease(.24, 1.1 * bend)
        height = n.plus(n.mul(folds, soft), n.mul(small, fine))
        weave = n.noise(3.2 if kind == "blanket" else 5.5, 1, .5, 0,
                        (1, 1, .25) if kind in ("felt", "blanket") else (.5, 1.6, 1.6))
        height = n.plus(height, n.mul(weave, .028 if kind in ("canvas", "webbing", "strap") else .016))
        shade = n.plus(n.fit(folds, 0, 1, 1 - .36 * weight, 1.06), n.fit(small, 0, 1, -.2 * weight, .04))
        shade = n.mul(shade, n.fit(broad, .3, .7, .8, 1.14))
        shade = n.mul(shade, n.fit(cloud, .25, .75, .88, 1.1))
        shade = n.mul(shade, n.fit(weave, .25, .75, .86, 1.12))
        shade = n.mul(shade, n.fit(grain, .25, .75, .91, 1.08))
        shade = n.mul(shade, n.plus(1, n.mul(groove, -.5)))
        height = n.plus(height, relief)
        color = n.gain(tint, shade)
        # Sun and handling bleach the raised cloth, sweat and oil darken patches.
        color = n.blend('MIX', n.mul(n.fit(cloud, .48, .85), .2), color, pale)
        color = n.blend('MIX', n.mul(n.fit(n.noise(.12, 5, .7, 1.2), .56, .78), .16), color, n.gain(tint, .45))
        color = n.blend('MIX', n.mul(n.fit(edge, .12, .5), .35), color, pale)
        rough = n.fit(cloud, .3, .7, .82, .95)
    elif kind in ("leather", "rubber"):
        cracks = n.fit(n.cells(1.7), 0, .12)
        pits = n.noise(3.4, 3, .6)
        height = n.plus(n.mul(cracks, .018), n.plus(n.mul(pits, .025), n.mul(n.crease(.3, 1), .09)))
        shade = n.mul(n.fit(cloud, .25, .75, .66, 1.25), n.fit(cracks, 0, 1, .8, 1.02))
        color = n.gain(tint, shade)
        wear = n.mul(n.fit(edge, .08, .4), n.fit(cloud, .3, .6, .3, 1))
        scuff = n.fit(n.noise(1.1, 5, .75, 1, (1, 1, .4)), .62, .76)
        tone = worn
        color = n.blend('MIX', n.mul(wear, .5), color, tone)
        color = n.blend('MIX', n.mul(scuff, .28), color, tone)
        rough = n.plus(n.fit(cloud, .25, .75, .4, .62), n.mul(scuff, .2))
    elif kind == "paint":
        # Sprayed steel with fine sand in the coat, rubbed at the rim.
        sand = n.noise(5.5, 2, .7)
        height = n.plus(n.mul(sand, .02), n.mul(n.noise(.16, 2), .07))
        color = n.gain(tint, n.mul(n.fit(broad, .3, .7, .74, 1.2), n.mul(n.fit(cloud, .25, .75, .84, 1.14), n.fit(sand, .2, .8, .86, 1.1))))
        chips = n.math('MAXIMUM', n.fit(n.noise(.9, 6, .8, .4), .68, .72),
                       n.mul(n.fit(edge, .16, .42), n.fit(n.noise(1.3, 4, .7), .46, .56)))
        color = n.blend('MIX', n.mul(n.fit(n.noise(.35, 5, .75, 2, (1, 1, .3)), .54, .72), .3), color, _rgb(122, 106, 80))
        color = n.blend('MIX', n.mul(chips, .72), color, _rgb(86, 78, 70))
        rough = n.fit(cloud, .25, .75, .44, .68)
        metal = n.mul(chips, .35)
    elif kind in ("steel", "brass"):
        color = n.gain(tint, n.mul(n.fit(cloud, .25, .75, .55, 1.15), n.fit(grain, .2, .8, .85, 1.1)))
        color = n.blend('MIX', n.mul(n.fit(edge, .1, .4), .45), color, _rgb(176, 170, 158) if kind == "steel" else _rgb(214, 176, 112))
        rough, metal = n.fit(cloud, .25, .75, .34, .62), .85
    elif kind == "wood":
        lines = n.noise(1.6, 4, .6, .6, (1, 1, .12))
        color = n.gain(tint, n.mul(n.fit(lines, .3, .7, .62, 1.2), n.fit(cloud, .25, .75, .82, 1.1)))
        height, rough = n.mul(lines, .03), n.fit(cloud, .3, .7, .5, .72)
    elif kind == "skin":
        pores = n.noise(4.6, 3, .7)
        blotch = n.noise(.55, 4, .6, .5)
        lines = n.plus(n.mul(n.crease(1.1, .6, (.5, .5, 2.2)), .5), n.mul(n.crease(2.6, .8), .5))
        color = n.gain(tint, n.mul(n.fit(pores, .2, .8, .9, 1.07), n.fit(blotch, .25, .75, .87, 1.08)))
        color = n.blend('MULTIPLY', n.mul(n.fit(blotch, .5, .72), .32), color, _rgb(232, 168, 152))
        # Smeared dirt and soot from the field.
        color = n.blend('MIX', n.mul(n.fit(n.noise(.3, 5, .72, 1.4), .54, .7), .24), color, _rgb(70, 52, 38))
        color = n.gain(color, n.fit(lines, .2, .9, .84, 1.03))
        # Single hairs of brows and a shaved beard, by the density in the tint alpha.
        hairs = n.math('MAXIMUM', n.noise(9, 2, .8, 0, (1, 1, .35)), n.noise(8, 2, .8, 0, (.4, .4, 1)))
        beard = n.add("Attribute", attribute_name=TINT).outputs["Alpha"]
        root = n.fit(n.plus(hairs, n.mul(beard, .3)), .62, .72)
        color = n.blend('MIX', n.mul(root, n.math('MINIMUM', n.mul(beard, 1.6), .92)), color, _rgb(44, 33, 26))
        height = n.plus(n.plus(n.mul(pores, .045), n.mul(lines, .035)), n.mul(n.mul(root, beard), .03))
        rough = n.fit(blotch, .3, .7, .5, .68)
    elif kind == "hand":
        # Fine diamond lines, blotches and ground-in dirt.
        lines = n.fit(n.cells(3.6), 0, .09)
        pores = n.noise(8, 2, .7)
        blotch = n.noise(.5, 4, .6, .5)
        color = n.gain(tint, n.mul(n.fit(blotch, .25, .75, .84, 1.12), n.fit(pores, .2, .8, .93, 1.05)))
        color = n.gain(color, n.fit(lines, 0, 1, .88, 1.01))
        color = n.blend('MULTIPLY', n.mul(n.fit(n.noise(1.1, 3, .6), .5, .72), .4), color, _rgb(236, 176, 160))
        color = n.blend('MIX', n.mul(n.fit(n.noise(.42, 5, .74, 1.4), .47, .66), .55), color, _rgb(66, 50, 36))
        height, rough = n.plus(n.mul(lines, .008), n.mul(pores, .008)), n.fit(blotch, .3, .7, .52, .68)
    elif kind == "nail":
        color, rough = n.gain(tint, n.fit(cloud, .25, .75, .85, 1.08)), .36
    elif kind == "face":
        # Painted by visage.py and wrapped around the neck axis.
        axis = n.add("SeparateXYZ")
        n.link(n.position(), axis.inputs[0])
        x, y, z = axis.outputs
        place = n.add("CombineXYZ")
        n.link(n.plus(n.mul(n.math('ARCTAN2', y, x), .15915494), .5), place.inputs[0])
        n.link(n.mul(n.plus(z, -145), 1 / 32), place.inputs[1])
        plate = {}
        for key in "CH":
            node = n.add("TexImage", image=bpy.data.images["Plate_" + key], extension='EXTEND')
            n.link(place.outputs[0], node.inputs[0])
            plate[key] = node.outputs[0]
        relief = n.add("SeparateColor")
        n.link(plate["H"], relief.inputs[0])
        color, height, rough = plate["C"], relief.outputs[0], relief.outputs[1]
    elif kind == "hair":
        strands = n.noise(5, 3, .7, .3, (1, 1, .14))
        color = n.gain(tint, n.fit(strands, .25, .75, .5, 1.45))
        height, rough = n.mul(strands, .1), .88
    elif kind == "eye":
        color, rough = tint, .12
    elif kind == "fur":
        clumps = n.noise(1.5, 4, .7, 1.4, (1, 1, .38))
        hairs = n.noise(6.5, 2, .8, .8, (1, 1, .22))
        lift = n.plus(n.mul(clumps, .7), n.mul(hairs, .3))
        color = n.gain(tint, n.mul(n.fit(lift, .32, .68, .34, 1.6), n.fit(broad, .3, .7, .85, 1.15)))
        color = n.blend('MIX', n.mul(n.fit(lift, .56, .74), .35), color, _rgb(150, 136, 114))
        height, rough = n.mul(lift, .55), .95
    return color, rough, metal, height


def _material(kind, images):
    material = bpy.data.materials.new("Skin_" + kind)
    n = Nodes(material)
    tint = n.add("Attribute", attribute_name=TINT).outputs["Color"]
    color, rough, metal, height = finish(n, kind, tint)
    near, far = n.occlusion(1.6), n.occlusion(9)
    cavity = n.mul(near, far)
    if kind != "eye":
        # Mud climbs from the boots and dust settles on everything that faces up.
        split = n.add("SeparateXYZ")
        n.link(n.position(), split.inputs[0])
        rise = n.fit(split.outputs[2], 2, 44, 1, 0)
        mud = n.fit(n.plus(n.mul(rise, .56), n.mul(n.noise(.2, 6, .75, 1), .62)), .56, 1)
        color = n.blend('MIX', n.mul(mud, .38), color, n.gain(_rgb(104, 88, 64), n.fit(n.noise(1.2, 4, .7), .3, .7, .7, 1.2)))
        rough = n.math('MAXIMUM', rough, n.mul(mud, .92))
        facing = n.add("SeparateXYZ")
        n.link(n.add("NewGeometry").outputs["Normal"], facing.inputs[0])
        color = n.gain(color, n.fit(facing.outputs[2], -1, 1, .84, 1.08))
        color = n.gain(color, n.fit(cavity, .05, .85, .42 if kind not in ("skin", "face", "hand", "nail") else .62, 1.02))
    bump = n.add("Bump")
    bump.inputs["Strength"].default_value = 1
    n.link(height, bump.inputs["Height"])
    bump.inputs["Distance"].default_value = 1
    shader = n.add("BsdfDiffuse")
    n.link(bump.outputs[0], shader.inputs["Normal"])
    emit = {}
    for key in ("BC", "ORM"):
        emit[key] = n.add("Emission")
    n.link(color, emit["BC"].inputs[0])
    pack = n.add("CombineColor")
    for value, socket in zip((n.fit(cavity, 0, 1, .15, 1), rough, metal), pack.inputs):
        n.link(value, socket)
    n.link(pack.outputs[0], emit["ORM"].inputs[0])
    output = n.add("OutputMaterial")
    targets = {}
    for key in MAPS:
        targets[key] = n.add("TexImage", image=images[key])
    surfaces = {"BC": emit["BC"].outputs[0], "ORM": emit["ORM"].outputs[0], "N": shader.outputs[0]}
    return material, lambda key: (n.link(surfaces[key], output.inputs[0]), setattr(n.tree.nodes, "active", targets[key]))


def _join(meshes):
    """Bake the modules as worn, so belts and straps shade the cloth below them."""
    copies = []
    for obj in meshes:
        copy = obj.copy()
        copy.data = obj.data.copy()
        copy.modifiers.clear()
        copy.parent = None
        bpy.context.collection.objects.link(copy)
        copies.append(copy)
    bpy.ops.object.select_all(action='DESELECT')
    for copy in copies:
        copy.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    return copies[0]


def _hidden(mesh):
    """Share of each face that something else covers within a few millimetres."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices[:] for p in mesh.polygons])
    return np.array([tree.ray_cast(p.center + p.normal * .02, p.normal, 1.6)[3] is not None for p in mesh.polygons])


def unwrap(obj, detail):
    """Project smooth patches, then give faces and hands more room than covered cloth."""
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.22, island_margin=0, area_weight=.3, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    mesh = obj.data
    uv = np.empty(len(mesh.loops) * 2, dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape((-1, 2))
    corners = np.empty(len(mesh.loops), dtype=np.int64)
    mesh.loops.foreach_get("vertex_index", corners)
    # Group faces whose corners share both the vertex and the coordinate.
    key = np.column_stack((corners, np.round(uv * 1e5).astype(np.int64)))
    _, welded = np.unique(key, axis=0, return_inverse=True)
    welded = welded.reshape(-1)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    faces = np.repeat(np.arange(len(mesh.polygons)), 3)
    graph = coo_matrix((np.ones(len(faces)), (faces, welded + len(mesh.polygons))),
                       shape=(len(mesh.polygons) + welded.max() + 1,) * 2)
    _, label = connected_components(graph, directed=False)
    label = label[:len(mesh.polygons)]
    area = np.array([p.area for p in mesh.polygons])
    total = np.bincount(label, area)
    covered = np.bincount(label, area * _hidden(mesh)) / np.maximum(total[:label.max() + 1], 1e-9)
    want = np.bincount(label, area * detail(mesh)) / np.maximum(total, 1e-9)
    scale = want * np.where(covered > .85, .3, np.where(covered > .5, .7, 1))
    each = label[faces]
    count = np.bincount(each)
    middle = np.column_stack([np.bincount(each, uv[:, k]) / np.maximum(count, 1) for k in (0, 1)])
    uv = middle[each] + (uv - middle[each]) * scale[each][:, None]
    mesh.uv_layers.active.data.foreach_set("uv", uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=.0012, shape_method='CONCAVE')
    bpy.ops.object.mode_set(mode='OBJECT')


def _detail(mesh, arms):
    kinds = np.empty(len(mesh.vertices), dtype=np.int32)
    mesh.attributes[KIND].data.foreach_get("value", kinds)
    boost = np.array([{"skin": 1.7, "face": 2.6, "hand": 2, "nail": 2, "eye": 2.2, "hair": 1.1}.get(k, 1) for k in KINDS])
    # The arms double as the first person view.
    return np.array([max(boost[kinds[p.vertices[0]]], 1.5 if p.vertices[0] in arms else 1) for p in mesh.polygons])


def bake(name, meshes, size=SIZE, samples=12, folder=None, beside=()):
    """Give all modules their final coordinates and write the three maps.

    Meshes in beside only cast their shadow into the crevices.
    """
    folder = folder or ART / "Materials"
    scene = bpy.context.scene
    whole = _join(meshes)
    start = 0
    arms = range(0)
    for obj in meshes:
        if obj.name.endswith("_Arms"):
            arms = range(start, start + len(obj.data.vertices))
        start += len(obj.data.vertices)
    unwrap(whole, lambda mesh: _detail(mesh, arms))
    images = {}
    for key in MAPS:
        image = images[key] = bpy.data.images.new(f"T_{name}_{key}", size, size, alpha=False)
        image.colorspace_settings.name = 'sRGB' if key == "BC" else 'Non-Color'
        image.generated_color = (.5, .5, 1, 1) if key == "N" else (.3, .26, .2, 1) if key == "BC" else (1, .8, 0, 1)
    mesh = whole.data
    kinds = np.empty(len(mesh.vertices), dtype=np.int32)
    mesh.attributes[KIND].data.foreach_get("value", kinds)
    used = sorted(set(kinds.tolist()))
    mesh.materials.clear()
    switches = []
    for k in used:
        material, switch = _material(KINDS[k], images)
        mesh.materials.append(material)
        switches.append(switch)
    mesh.polygons.foreach_set("material_index", [used.index(kinds[p.vertices[0]]) for p in mesh.polygons])
    hidden = [o for o in scene.objects if o is not whole and o not in beside and not o.hide_render]
    for obj in hidden:
        obj.hide_render = True
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.bake.margin = 6
    bpy.ops.object.select_all(action='DESELECT')
    whole.select_set(True)
    bpy.context.view_layer.objects.active = whole
    for key in MAPS:
        for switch in switches:
            switch(key)
        bpy.ops.object.bake(type='NORMAL' if key == "N" else 'EMIT', use_clear=False)
        images[key].filepath_raw = str(folder / f"T_{name}_{key}.png")
        images[key].file_format = 'PNG'
        images[key].save()
    for obj in hidden:
        obj.hide_render = False
    # Joined corners keep the order of the modules.
    coords = np.empty(len(mesh.loops) * 2, dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", coords)
    start = 0
    for obj in meshes:
        count = len(obj.data.loops) * 2
        obj.data.uv_layers.active.data.foreach_set("uv", coords[start:start + count])
        start += count
    bpy.data.objects.remove(whole)
    for image in images.values():
        bpy.data.images.remove(image)
    settle(meshes)


def settle(meshes):
    """Drop the authoring data. White vertex colour leaves the maps untouched."""
    for obj in meshes:
        for key in (KIND, TINT):
            obj.data.attributes.remove(obj.data.attributes[key])
        wear = obj.data.color_attributes["FieldWear"]
        wear.data.foreach_set("color", [1.0] * (4 * len(obj.data.loops)))
