"""Procedural finishes and the texture bake for one weapon.

Each finish is a full material in object space. bake() renders colour, occlusion/roughness/metal
and rounded-edge normals into one unique UV set. No photos or game textures are used.
"""

import bpy

# base colour (linear), roughness, metal, edge colour, edge strength, bump kind, bump strength, grain
FINISH = {
    "chrome": dict(base=(.70, .70, .71), rough=.21, metal=1, edge=(.80, .80, .81), wear=.25, bump="brush", depth=.018),
    "satin": dict(base=(.42, .42, .43), rough=.36, metal=1, edge=(.72, .72, .73), wear=.35, bump="brush", depth=.03),
    "blued": dict(base=(.055, .058, .066), rough=.33, metal=1, edge=(.30, .30, .31), wear=.8, bump="fine", depth=.06),
    "black": dict(base=(.045, .045, .047), rough=.46, metal=.9, edge=(.24, .24, .25), wear=.8, bump="fine", depth=.12),
    "alloy": dict(base=(.078, .083, .094), rough=.42, metal=.9, edge=(.46, .47, .49), wear=.95, bump="fine", depth=.14),
    "steel": dict(base=(.060, .064, .072), rough=.40, metal=.95, edge=(.50, .51, .53), wear=1, bump="fine", depth=.12),
    "gunmetal": dict(base=(.135, .140, .150), rough=.42, metal=.95, edge=(.5, .5, .52), wear=1, bump="fine", depth=.12),
    "worn": dict(base=(.22, .22, .23), rough=.34, metal=1, edge=(.5, .5, .5), wear=.5, bump="brush", depth=.04),
    "polymer": dict(base=(.017, .017, .018), rough=.58, metal=0, edge=(.055, .055, .057), wear=.6, bump="mould", depth=.16),
    "composite": dict(base=(.025, .027, .029), rough=.68, metal=0, edge=(.09, .095, .10), wear=.7, bump="paint", depth=.3),
    "pebble": dict(base=(.013, .013, .014), rough=.62, metal=0, edge=(.05, .05, .05), wear=.5, bump="pebble", depth=.85),
    "rubber": dict(base=(.014, .014, .014), rough=.82, metal=0, edge=(.04, .04, .04), wear=.4, bump="mould", depth=.3),
    "olive": dict(base=(.080, .094, .061), rough=.70, metal=0, edge=(.20, .23, .15), wear=.55, bump="paint", depth=.28),
    "stipple": dict(base=(.080, .094, .061), rough=.76, metal=0, edge=(.17, .19, .13), wear=.4, bump="pebble", depth=.4),
    "bakelite": dict(base=(.31, .092, .028), rough=.38, metal=0, edge=(.58, .24, .08), wear=.45, bump="swirl", depth=.05),
    "umber": dict(base=(.050, .019, .010), rough=.40, metal=0, edge=(.16, .08, .045), wear=.5, bump="swirl", depth=.08),
    "resin": dict(base=(.017, .018, .020), rough=.30, metal=0, edge=(.085, .088, .092), wear=.5, bump="swirl", depth=.06),
    "walnut": dict(base=(.150, .056, .022), rough=.46, metal=0, edge=(.27, .14, .07), wear=.55, bump="wood", depth=.22),
    "birch": dict(base=(.30, .125, .040), rough=.42, metal=0, edge=(.44, .24, .11), wear=.5, bump="wood", depth=.22),
    "brass": dict(base=(.60, .38, .12), rough=.30, metal=1, edge=(.8, .6, .3), wear=.3, bump="brush", depth=.02),
    "copper": dict(base=(.52, .20, .09), rough=.32, metal=1, edge=(.75, .42, .26), wear=.25, bump="brush", depth=.02),
    "shell": dict(base=(.30, .018, .014), rough=.42, metal=0, edge=(.42, .06, .04), wear=.2, bump=None, depth=0),
    "white": dict(base=(.75, .75, .70), rough=.5, metal=0, edge=(.8, .8, .75), wear=0, bump=None, depth=0),
    "glass": dict(base=(.030, .085, .105), rough=.07, metal=.6, edge=(.02, .03, .05), wear=0, bump=None, depth=0),
    "void": dict(base=(.004, .004, .004), rough=.85, metal=0, edge=(.004, .004, .004), wear=0, bump=None, depth=0),
}


class Graph:
    def __init__(self, material):
        material.use_nodes = True
        self.tree = material.node_tree
        self.tree.nodes.clear()

    def node(self, kind, **values):
        node = self.tree.nodes.new("ShaderNode" + kind)
        inputs = values.pop("inputs", {})
        for key, value in values.items():
            setattr(node, key, value)
        for key, value in inputs.items():
            if hasattr(value, "links") or isinstance(value, bpy.types.NodeSocket):
                self.tree.links.new(value, node.inputs[key])
            else:
                node.inputs[key].default_value = value
        return node

    def math(self, op, a, b=0.0, clamp=False):
        return self.node("Math", operation=op, use_clamp=clamp, inputs={0: a, 1: b}).outputs[0]

    def ramp(self, value, low, high):
        return self.node("MapRange", clamp=True, interpolation_type='SMOOTHSTEP',
                         inputs={0: value, 1: low, 2: high, 3: 0.0, 4: 1.0}).outputs[0]

    def blend(self, factor, a, b):
        node = self.node("Mix", data_type='RGBA')
        for socket, value in ((node.inputs[0], factor), (node.inputs[6], a), (node.inputs[7], b)):
            if isinstance(value, bpy.types.NodeSocket):
                self.tree.links.new(value, socket)
            else:
                socket.default_value = value
        return node.outputs[2]

    def noise(self, vector, scale, detail=3.0, rough=.55):
        return self.node("TexNoise", inputs={"Vector": vector, "Scale": scale, "Detail": detail,
                                             "Roughness": rough}).outputs[0]


def wear_graph(material, finish, edge_radius=.07):
    """Build colour, ORM and bump. Returns the graph and its sockets."""
    f = FINISH[finish]
    g = Graph(material)
    place = g.node("TexCoord").outputs["Object"]
    stretch = lambda x, y, z: g.node("Mapping", inputs={"Vector": place, "Scale": (x, y, z)}).outputs[0]
    flat = g.node("NewGeometry").outputs["Normal"]
    rounded = g.node("Bevel", samples=8, inputs={"Radius": edge_radius}).outputs[0]
    wide = g.node("Bevel", samples=8, inputs={"Radius": edge_radius * 2.2}).outputs[0]
    bend = g.math("SUBTRACT", 1.0, g.node("VectorMath", operation='DOT_PRODUCT',
                                        inputs={0: flat, 1: wide}).outputs["Value"])
    outside = g.node("AmbientOcclusion", samples=8, inside=True, inputs={"Distance": .5}).outputs["AO"]
    ao = g.node("AmbientOcclusion", samples=12, inputs={"Distance": 2.5}).outputs["AO"]
    near = g.node("AmbientOcclusion", samples=8, inputs={"Distance": .45}).outputs["AO"]
    cloud = g.noise(place, .35, 4.0)
    chips = g.noise(place, 2.6, 6.0, .7)
    # Paint leaves convex edges first, in broken patches. Inside occlusion tells convex from concave.
    convex = g.ramp(g.math("SUBTRACT", 1.0, outside), .15, .5)
    edge = g.math("MULTIPLY", g.ramp(bend, .01, .10), convex)
    edge = g.math("MULTIPLY", edge, g.ramp(chips, .42, .66))
    edge = g.math("MULTIPLY", edge, f["wear"], clamp=True)
    # Fine hairline scratches in two directions.
    lines = g.noise(stretch(.25, 9, 9), 2.2, 2.0)
    slant = g.noise(g.node("Mapping", inputs={"Vector": place, "Rotation": (0, .6, .2),
                                              "Scale": (.3, 11, 11)}).outputs[0], 1.8, 2.0)
    scratch = g.math("MULTIPLY", g.math("MAXIMUM", g.ramp(lines, .70, .74), g.ramp(slant, .71, .75)),
                     .35 * f["wear"])
    exposed = g.math("MAXIMUM", edge, scratch)
    height = None
    base = (*f["base"], 1)
    kind = f["bump"]
    if kind == "brush":
        height = g.noise(stretch(.12, 16, 16), 3.0, 3.0)
    elif kind == "fine":
        height = g.noise(place, 38.0, 2.0)
    elif kind == "mould":
        height = g.noise(place, 24.0, 3.0)
    elif kind == "paint":
        height = g.noise(place, 14.0, 4.0)
    elif kind == "swirl":
        height = g.noise(place, 3.0, 3.0)
        base = g.blend(g.ramp(g.noise(stretch(.6, 1.6, .6), .9, 5.0, .65), .35, .7), base,
                       (f["base"][0] * .72, f["base"][1] * .62, f["base"][2] * .58, 1))
    elif kind == "pebble":
        cell = g.node("TexVoronoi", feature='F1', inputs={"Vector": place, "Scale": 9.5, "Randomness": .9})
        height = g.ramp(cell.outputs["Distance"], .62, .12)
    elif kind == "wood":
        warp = g.noise(stretch(.10, 1, 1), .8, 3.0)
        # Growth rings lie at a slant, so they run along the top as well as along the sides. Their edges are
        # soft: a hard edge draws a circle wherever the surface curves through it.
        slant = g.node("Mapping", inputs={"Vector": place, "Rotation": (1.0, 0, 0), "Scale": (.05, .7, 1)}).outputs[0]
        ring = g.node("TexWave", wave_type='BANDS', bands_direction='Z', wave_profile='SIN', inputs={
            "Vector": slant, "Scale": .55, "Distortion": g.math("MULTIPLY", warp, 16.0),
            "Detail": 3.0, "Detail Scale": 1.2}).outputs["Fac"]
        pore = g.noise(stretch(.22, 12, 12), 2.6, 3.0)
        dark = g.math("MULTIPLY", g.ramp(pore, .54, .72), .5)
        base = g.blend(g.math("MULTIPLY", ring, .75), base, (f["base"][0] * .55, f["base"][1] * .48, f["base"][2] * .45, 1))
        base = g.blend(dark, base, (f["base"][0] * .28, f["base"][1] * .24, f["base"][2] * .25, 1))
        height = g.math("SUBTRACT", 1.0, g.ramp(pore, .52, .75))
    # Slight tone drift, then dirt in the crevices.
    tone = g.blend(g.ramp(cloud, .35, .7), (.86, .86, .86, 1), (1.1, 1.1, 1.1, 1))
    mul = g.node("Mix", data_type='RGBA', blend_type='MULTIPLY')
    mul.inputs[0].default_value = 1
    for socket, value in ((mul.inputs[6], base), (mul.inputs[7], tone)):
        if isinstance(value, bpy.types.NodeSocket):
            g.tree.links.new(value, socket)
        else:
            socket.default_value = value
    colour = g.blend(exposed, mul.outputs[2], (*f["edge"], 1))
    dirt = g.math("MULTIPLY", g.math("SUBTRACT", 1.0, g.ramp(near, .15, .85)), .55)
    colour = g.blend(dirt, colour, (.012, .010, .008, 1))
    spread = g.math("MULTIPLY", g.math("SUBTRACT", cloud, .5), .22)
    rough = g.math("ADD", f["rough"], spread)
    if kind == "brush":
        rough = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", height, .5), .30))
    rough = g.math("ADD", rough, g.math("MULTIPLY", dirt, .35))
    rough = g.math("SUBTRACT", rough, g.math("MULTIPLY", exposed, .08), clamp=True)
    rough = g.math("MAXIMUM", rough, .06)
    bare = 1.0 if f["metal"] > .5 else f["metal"]
    metal = g.math("MAXIMUM", f["metal"], g.math("MULTIPLY", exposed, bare))
    metal = g.math("MULTIPLY", metal, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", dirt, .8)))
    normal = rounded
    if height is not None:
        normal = g.node("Bump", inputs={"Strength": f["depth"], "Distance": .06, "Height": height,
                                        "Normal": rounded}).outputs[0]
    orm = g.node("CombineColor", inputs={0: ao, 1: rough, 2: metal}).outputs[0]
    return g, colour, orm, normal, rough, metal


def unwrap(obj, margin=.004):
    layer = obj.data.uv_layers.new(name="Unique")
    layer.active = True
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.05, island_margin=0, area_weight=.4, correct_aspect=True)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=margin)
    bpy.ops.object.mode_set(mode='OBJECT')


def bake(obj, folder, size=2048, samples=12):
    """Write T_<Weapon>_BC/N/ORM.png and leave obj with one MI_<Weapon> slot."""
    name = obj.name.removeprefix("SKM_")
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = False
    scene.render.bake.margin = max(4, size // 128)
    scene.render.bake.use_clear = True
    setups = []
    for slot in obj.material_slots:
        g, colour, orm, normal, rough, metal = wear_graph(slot.material, slot.material.name)
        out = g.node("OutputMaterial")
        light = g.node("Emission")
        solid = g.node("BsdfPrincipled", inputs={"Normal": normal})
        target = g.node("TexImage")
        g.tree.nodes.active = target
        setups.append((g, colour, orm, out, light, solid, target))
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    for key in ("BC", "ORM", "N"):
        image = bpy.data.images.new(f"T_{name}_{key}", size, size, alpha=False, float_buffer=False)
        image.colorspace_settings.name = 'sRGB' if key == "BC" else 'Non-Color'
        for g, colour, orm, out, light, solid, target in setups:
            target.image = image
            if key == "N":
                g.tree.links.new(solid.outputs[0], out.inputs[0])
            else:
                g.tree.links.new(colour if key == "BC" else orm, light.inputs[0])
                g.tree.links.new(light.outputs[0], out.inputs[0])
        bpy.ops.object.bake(type='NORMAL' if key == "N" else 'EMIT', normal_space='TANGENT')
        path = folder / f"T_{name}_{key}.png"
        image.filepath_raw = str(path)
        image.file_format = 'PNG'
        image.save()
        paths[key] = path
    return paths


def textured(material, paths):
    """Preview material that reads the baked maps the way M_Field does."""
    g = Graph(material)
    maps = {}
    for key, path in paths.items():
        image = bpy.data.images.load(str(path), check_existing=True)
        image.colorspace_settings.name = 'sRGB' if key == "BC" else 'Non-Color'
        maps[key] = g.node("TexImage", image=image).outputs[0]
    split = g.node("SeparateColor", inputs={0: maps["ORM"]})
    normal = g.node("NormalMap", inputs={"Color": maps["N"]}).outputs[0]
    shader = g.node("BsdfPrincipled", inputs={"Base Color": maps["BC"], "Roughness": split.outputs[1],
                                              "Metallic": split.outputs[2], "Normal": normal})
    g.tree.links.new(shader.outputs[0], g.node("OutputMaterial").inputs[0])
    return material


def dress(obj, paths):
    """Replace every finish by the single baked material."""
    material = textured(bpy.data.materials.new("MI_" + obj.name.removeprefix("SKM_")), paths)
    obj.data.materials.clear()
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.material_index = 0


def flat(obj):
    """Quick colours without a bake, for judging the shape."""
    for material in obj.data.materials:
        f = FINISH[material.name]
        g = Graph(material)
        shader = g.node("BsdfPrincipled", inputs={"Base Color": (*f["base"], 1), "Roughness": f["rough"],
                                                  "Metallic": f["metal"]})
        g.tree.links.new(shader.outputs[0], g.node("OutputMaterial").inputs[0])
