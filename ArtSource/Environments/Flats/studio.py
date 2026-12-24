"""Build the Flats set in Blender 5.3 or its Python module.

python studio.py -- OUT [sheet] [fbx] [example] [only=Name,Name] [group=Facade,Pool] [samples=24] [width=800] [GPU]
OUT receives textures, FBX files with UBX collision boxes, layout.json and pictures.
"""
import json
from math import atan, radians, tan
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core
import finishes
import meshes as finish
import palette

args = sys.argv[sys.argv.index("--")+1:]
OUT = Path(args[0]).resolve()
EXPORT, VIEWS = OUT/"Export", OUT/"Views"
for folder in (EXPORT, VIEWS):
    folder.mkdir(parents=True, exist_ok=True)
opt = dict(a.split("=", 1) for a in args[1:] if "=" in a)


def modules():
    import importlib
    return [importlib.import_module(n) for n in ("facade", "interior", "home", "roof", "playground", "pool", "works", "garages", "rubble", "wrecks", "estate")
            if (HERE/(n+".py")).exists()]


g = core.Kit()
palette.build(g)
for m in modules():
    m.build(g)
chosen = [k for k, p in g.parts.items()
          if ("only" not in opt or k[len(core.PREFIX):] in opt["only"].split(","))
          and ("group" not in opt or p["group"] in opt["group"].split(","))]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
culled = finish.one_sided(g.parts)
props = {}


def surface(key):
    spec = g.materials[key]
    path = EXPORT/f"T_{key}.png"
    stamp = EXPORT/f"T_{key}.txt"
    if not path.exists() or not stamp.exists() or stamp.read_text() != repr(spec):
        finishes.create(EXPORT, key, spec)
        stamp.write_text(repr(spec))
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    rough = {"glass": .28, "metal": .64, "tarp": .58, "paint": .42, "ceramic": .45, "corroded": .62, "lino": .6}.get(spec[1], .9)
    b.inputs["Roughness"].default_value = rough
    t = n.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(path))
    l.new(t.outputs[0], b.inputs["Base Color"])
    normal = EXPORT/f"T_{key}_N.png"
    if normal.exists():
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(normal))
        t.image.colorspace_settings.name = "Non-Color"
        f = n.new("ShaderNodeVectorMath")
        f.operation = "MULTIPLY_ADD"
        f.inputs[1].default_value, f.inputs[2].default_value = (1, -1, 1), (0, 1, 0)
        k = n.new("ShaderNodeNormalMap")
        l.new(t.outputs[0], f.inputs[0])
        l.new(f.outputs[0], k.inputs["Color"])
        l.new(k.outputs[0], b.inputs["Normal"])
    props[key] = dict(bump=normal.exists(), rough=rough, sky=False, two_sided=key not in culled)
    return m


mats = {k: surface(k) for k in sorted({s for n in chosen for s in g.parts[n]["slots"]} | {"flats_earth"})}


def mesh(key):
    part = g.parts[key]
    faces, ids, uv, used, o = [], [], [], set(), 0
    for f, s in zip(part["faces"], part["ids"], strict=True):
        sign = tuple(sorted(f))
        if sign not in used:
            used.add(sign)
            faces.append(f)
            ids.append(s)
            uv.extend(part["uv"][o:o+len(f)])
        o += len(f)
    me = bpy.data.meshes.new("SM_"+key)
    me.from_pydata(part["verts"], [], faces)
    for s in part["slots"]:
        me.materials.append(mats[s])
    me.polygons.foreach_set("material_index", np.array(ids, dtype="i"))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uv, dtype="f").ravel())
    if me.validate(verbose=False):
        raise ValueError(key+": invalid geometry")
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.to_mesh(me)
    bm.free()
    me.update()
    finish.smooth(me)
    return me


(OUT/"labels.json").write_text(json.dumps(g.labels))
meshes = {k: mesh(k) for k in chosen}
meta = {}
for k, me in meshes.items():
    v = np.array(g.parts[k]["verts"])
    me.calc_loop_triangles()
    meta[k] = dict(group=g.parts[k]["group"], label=g.labels[k], slots=g.parts[k]["slots"], boxes=g.parts[k]["boxes"],
                   lo=v.min(0).tolist(), hi=v.max(0).tolist(), tris=len(me.loop_triangles))
    print(f"{k:32} {len(me.loop_triangles):6} tris {len(meta[k]['boxes']):3} boxes "
          + " x ".join(f"{b-a:.2f}" for a, b in zip(meta[k]["lo"], meta[k]["hi"])), flush=True)

if "fbx" in args:
    for k, me in meshes.items():
        obj = bpy.data.objects.new(me.name, me)
        sc.collection.objects.link(obj)
        group = [obj]
        for i, (c, s, a) in enumerate(meta[k]["boxes"]):
            bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=(0, 0, radians(a)))
            hull = bpy.context.object
            hull.name, hull.scale = f"UBX_{me.name}_{i:02d}", s
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            group.append(hull)
        bpy.ops.object.select_all(action="DESELECT")
        for o in group:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.export_scene.fbx(filepath=str(EXPORT/(me.name+".fbx")), use_selection=True, axis_forward="-Y", axis_up="Z",
                                 global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", bake_anim=False,
                                 use_mesh_modifiers=False, mesh_smooth_type="FACE", object_types={"MESH"}, path_mode="STRIP")
        for o in group:
            bpy.data.objects.remove(o, do_unlink=True)
    (EXPORT/"layout.json").write_text(json.dumps(dict(materials=props, assets=meta), indent=1))
    print("EXPORTED", len(meshes), flush=True)

# The light of the Crash studio.
w = bpy.data.worlds.new("Haze")
sc.world = w
w.use_nodes = True
n, l = w.node_tree.nodes, w.node_tree.links
bg = n["Background"]
bg.inputs[0].default_value, bg.inputs[1].default_value = (.56, .78, 1, 1), .91
haze = n.new("ShaderNodeBackground")
haze.inputs[0].default_value = (.66, .72, .69, 1)
mix, ray = n.new("ShaderNodeMixShader"), n.new("ShaderNodeLightPath")
l.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
l.new(bg.outputs[0], mix.inputs[1])
l.new(haze.outputs[0], mix.inputs[2])
l.new(mix.outputs[0], n["World Output"].inputs[0])
lamp = bpy.data.lights.new("Sun", "SUN")
lamp.energy, lamp.angle, lamp.color = 4.9, radians(3.2), (1, .97, .82)
sun = bpy.data.objects.new("Sun", lamp)
sc.collection.objects.link(sun)
sc.render.engine = "CYCLES"
sc.cycles.samples = int(opt.get("samples", 24))
sc.cycles.max_bounces = 8
sc.cycles.use_denoising = True
sc.render.use_persistent_data = True
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 93
if "GPU" in args:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "OPTIX"
    pr.refresh_devices()
    for d in pr.devices:
        d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 900


def shoot(name, eye, target, lens, size):
    cam.data.lens = lens
    cam.location = eye
    cam.rotation_euler = (Vector(target)-Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = str(VIEWS/(name+".jpg"))
    bpy.ops.render.render(write_still=True)


def link(key, pos=(0, 0, 0), yaw=0):
    o = bpy.data.objects.new(key, meshes[key])
    o.location, o.rotation_euler.z = pos, radians(yaw)
    sc.collection.objects.link(o)
    return o


if "sheet" in args:
    sun.rotation_euler = Vector((.52, .62, -.95)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_plane_add(size=400)
    floor = bpy.context.object
    floor.data.materials.append(mats["flats_earth"])
    for u in floor.data.uv_layers[0].data:
        u.uv = u.uv*130
    wide = int(opt.get("width", 800))
    turn = json.loads((HERE/"angles.json").read_text()) if (HERE/"angles.json").exists() else {}
    for k in chosen:
        o = link(k)
        lo, hi = Vector(meta[k]["lo"]), Vector(meta[k]["hi"])
        low = turn.get(k, {}).get("ground", 0 if g.parts[k]["group"] in ("Rubble", "Wrecks") else min(0, lo.z))
        floor.location.z = low
        mid = (lo+hi)/2
        a, up = turn.get(k, {}).get("view", (-32, 16))
        d = Vector((np.sin(radians(a))*np.cos(radians(up)), -np.cos(radians(a))*np.cos(radians(up)), np.sin(radians(up))))
        lens, half = 50, atan(18/50)
        # Move back until all corners fall inside the picture.
        right = d.cross(Vector((0, 0, 1))).normalized()
        top = right.cross(d).normalized()
        dist = 0
        for i in range(8):
            c = Vector((lo, hi)[i >> j & 1][j] for j in range(3))-mid
            depth = c.dot(d)
            dist = max(dist, depth+abs(c.dot(right))/tan(half)*1.1, depth+abs(c.dot(top))/(tan(half)*.75)*1.14)
        shoot(k, mid+d*dist, mid, lens, (wide, wide*3//4))
        bpy.data.objects.remove(o, do_unlink=True)

for a in args:
    if not a.startswith("example"):
        continue
    import example
    for name, spec in example.VIEWS.items():
        want = [v for v in spec["shots"] if "shots" not in opt or v in opt["shots"].split(",")]
        if not want:
            continue
        sun.rotation_euler = Vector((.62, .66, -.8)).to_track_quat("-Z", "Y").to_euler()
        made = [link(core.PREFIX+n, p, yaw) for n, p, yaw in spec["place"]()]
        lots = [(-300, 300, -300, 300)]
        if spec["hole"]:
            x0, x1, y0, y1 = spec["hole"]
            lots = [(-300, x0-.2, -300, 300), (x1+.2, 300, -300, 300), (x0-.2, x1+.2, -300, y0-.2), (x0-.2, x1+.2, y1+.2, 300)]
        for x0, x1, y0, y1 in lots:
            me = bpy.data.meshes.new("Ground")
            me.from_pydata([(x0, y0, -.02), (x1, y0, -.02), (x1, y1, -.02), (x0, y1, -.02)], [], [(0, 1, 2, 3)])
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c/3 for v in me.vertices for c in v.co[:2]])
            me.materials.append(mats["flats_earth"])
            made.append(bpy.data.objects.new("Ground", me))
            sc.collection.objects.link(made[-1])
        print("EXAMPLE", name, len(made), "pieces", sum(meta[o.name.split(".")[0]]["tris"] for o in made if o.name.startswith(core.PREFIX)), "tris", flush=True)
        wide = int(opt.get("width", 1280))
        base = sc.view_settings.exposure
        for v in want:
            eye, target, lens, *extra = spec["shots"][v]
            sc.view_settings.exposure = base+(extra[0] if extra else 0)
            shoot("Example_"+v, eye, target, lens, (wide, wide*9//16))
        for o in made:
            bpy.data.objects.remove(o, do_unlink=True)
