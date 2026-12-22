"""Build, export and render the set. See README.md.

python studio.py -- [export] [blend] [shot=NAME,NAME] [scene=NAME] [out=DIR] [samples=N] [width=N]
Runs in Blender 5.3 in background, or in Python 3.13 with the bpy 5.3 package."""
import importlib
import json
from math import radians, tan
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Crash"), str(HERE.parent/"Wawa")]
import finishes
import meshes as finish
import village

args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
options = dict(a.split("=", 1) for a in args if "=" in a)
OUT = HERE.parents[2]/"CallOfProMod/Saved/Sluisdorp"
EXPORT = OUT/"Export"
SHOTS = Path(options.get("out", OUT))
EXPORT.mkdir(parents=True, exist_ok=True)
SHOTS.mkdir(parents=True, exist_ok=True)
ROUGH = {"glass": .28, "metal": .64, "water": .12, "slate": .7, "pantile": .82, "setts": .72}

g = village.build()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Sluisdorp"
sc.unit_settings.system = "METRIC"
bpy.context.preferences.filepaths.save_version = 0
culled = finish.one_sided(g.parts)


def surface(key):
    spec = g.materials[key]
    path, bump = EXPORT/f"T_{key}.png", EXPORT/f"T_{key}_N.png"
    mark = EXPORT/f"T_{key}.spec"
    source = repr(spec)+str((HERE/"finishes.py").stat().st_mtime_ns if spec[1] in finishes.KINDS else "")
    if not mark.exists() or mark.read_text() != source:
        finishes.create(EXPORT, key, spec)
        mark.write_text(source)
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = nodes["Principled BSDF"]
    rough = ROUGH.get(spec[1], .9)
    bs.inputs["Roughness"].default_value = rough
    mat.diffuse_color = [*(float(c/255)**2.2 for c in bytes.fromhex(spec[0].strip("#"))), 1]

    def texture(file):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(file))
        return node
    links.new(texture(path).outputs[0], bs.inputs["Base Color"])
    if bump.exists():
        node = texture(bump)
        node.image.colorspace_settings.name = "Non-Color"
        flip = nodes.new("ShaderNodeVectorMath")
        flip.operation = "MULTIPLY_ADD"
        flip.inputs[1].default_value, flip.inputs[2].default_value = (1, -1, 1), (0, 1, 0)
        normal = nodes.new("ShaderNodeNormalMap")
        links.new(node.outputs[0], flip.inputs[0])
        links.new(flip.outputs[0], normal.inputs["Color"])
        links.new(normal.outputs[0], bs.inputs["Normal"])
    return mat, dict(bump=bump.exists(), rough=rough, sky=False, two_sided=key not in culled)


materials, meshes, meta = {}, {}, {}


def model(key):
    if key in meshes:
        return meshes[key]
    part = g.parts[key]
    faces, ids, coords, used, offset = [], [], [], set(), 0
    for face, slot in zip(part["faces"], part["ids"], strict=True):
        sign = tuple(sorted(face))
        if sign not in used:
            used.add(sign)
            faces.append(face)
            ids.append(slot)
            coords.extend(part["uv"][offset:offset+len(face)])
        offset += len(face)
    mesh = bpy.data.meshes.new("SM_"+key)
    mesh.from_pydata(part["verts"], [], faces)
    for slot in part["slots"]:
        if slot not in materials:
            materials[slot] = surface(slot)
        mesh.materials.append(materials[slot][0])
    mesh.polygons.foreach_set("material_index", np.array(ids, dtype="i"))
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(coords, dtype="f").ravel())
    if mesh.validate(verbose=False):
        raise ValueError(f"{key} has invalid geometry")
    mesh.update()
    finish.smooth(mesh)
    pts = np.array(part["verts"])
    meta[key] = dict(group=part["group"], slots=part["slots"], boxes=part["boxes"], lo=pts.min(0).tolist(),
                     hi=pts.max(0).tolist(), tris=sum(len(f)-2 for f in faces))
    meshes[key] = mesh
    return mesh


def place(key, pos=(0, 0, 0), yaw=0):
    obj = bpy.data.objects.new(key, model(key))
    sc.collection.objects.link(obj)
    obj.location, obj.rotation_euler.z = pos, radians(yaw)
    return obj


def export(key):
    obj = place(key)
    chosen = [obj]
    for i, (center, size, angle) in enumerate(meta[key]["boxes"]):
        bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=(0, 0, radians(angle)))
        hull = bpy.context.object
        hull.name, hull.scale = f"UBX_SM_{key}_{i:02d}", size
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        chosen.append(hull)
    bpy.ops.object.select_all(action="DESELECT")
    for o in chosen:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.name = "SM_"+key
    bpy.ops.export_scene.fbx(filepath=str(EXPORT/f"SM_{key}.fbx"), use_selection=True, axis_forward="-Y", axis_up="Z",
                             global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", bake_anim=False,
                             use_mesh_modifiers=False, mesh_smooth_type="FACE", object_types={"MESH"}, path_mode="STRIP")
    for o in chosen:
        bpy.data.objects.remove(o, do_unlink=True)


def light():
    """Sky and sun of our Crash."""
    world = bpy.data.worlds.new("Haze")
    sc.world = world
    world.use_nodes = True
    n, l = world.node_tree.nodes, world.node_tree.links
    sky = n["Background"]
    sky.inputs[0].default_value, sky.inputs[1].default_value = (.56, .78, 1, 1), .91
    haze = n.new("ShaderNodeBackground")
    haze.inputs[0].default_value = (.62, .69, .68, 1)
    mix, ray = n.new("ShaderNodeMixShader"), n.new("ShaderNodeLightPath")
    l.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
    l.new(sky.outputs[0], mix.inputs[1])
    l.new(haze.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], n["World Output"].inputs[0])
    data = bpy.data.lights.new("Sun", "SUN")
    data.energy, data.angle, data.color = 4.9, radians(3.2), (1, .97, .82)
    sun = bpy.data.objects.new("Sun", data)
    sc.collection.objects.link(sun)
    sun.rotation_euler = Vector((.62, .72, -1.05)).to_track_quat("-Z", "Y").to_euler()
    sc.render.engine = "CYCLES"
    sc.cycles.samples = int(options.get("samples", 24))
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = True
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x = int(options.get("width", 1280))
    sc.render.resolution_y = sc.render.resolution_x*9//16
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 93


def camera(pos, target, lens=32):
    data = bpy.data.cameras.new("Shot")
    data.lens, data.clip_end = lens, 900
    cam = bpy.data.objects.new("Shot", data)
    sc.collection.objects.link(cam)
    cam.location = pos
    cam.rotation_euler = (Vector(target)-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam


def floor(key="setts", size=60):
    me = bpy.data.meshes.new("Floor")
    me.from_pydata([(-size, -size, -.01), (size, -size, -.01), (size, size, -.01), (-size, size, -.01)], [], [(0, 1, 2, 3)])
    s = g.materials[key][2]
    uv = me.uv_layers.new()
    for loop in me.loops:
        v = me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (v.x/s, v.y/s)
    if key not in materials:
        materials[key] = surface(key)
    me.materials.append(materials[key][0])
    obj = bpy.data.objects.new("Floor", me)
    sc.collection.objects.link(obj)
    return obj


def shot(name):
    """One model, or all parts that share its name, on a plain floor. NAME@yaw turns the camera."""
    name, _, turn = name.partition("@")
    # A trailing "!" draws only that model, without the variants that share its name.
    exact, name = name.endswith("!"), name.rstrip("!")
    keys = [k for k in g.parts if k == village.PREFIX+name or not exact and k.startswith(village.PREFIX+name+"_")]
    assert keys, name
    if len(keys) > 1:
        keys = [k for k in keys if k[len(village.PREFIX):] not in village.LOOSE]
    move = {k: village.ASSEMBLY.get(k[len(village.PREFIX):], (0, 0, 0)) if len(keys) > 1 else (0, 0, 0) for k in keys}
    objs = [place(k, move[k]) for k in keys]
    lo = Vector([min(meta[k]["lo"][i]+move[k][i] for k in keys) for i in range(3)])
    hi = Vector([max(meta[k]["hi"][i]+move[k][i] for k in keys) for i in range(3)])
    mid, size = (lo+hi)/2, hi-lo
    a = radians(float(turn or 28))
    reach = max(size.x*.62+size.y*.45, size.z*1.05, .5)
    lens = 35
    dist = reach/tan(radians(27))*.92+size.y*.3
    from math import cos, sin
    eye = max(1.7, mid.z*1.15) if size.z > 2.5 else mid.z+dist*.32
    camera((mid.x-sin(a)*dist, mid.y-cos(a)*dist, eye), (mid.x, mid.y, mid.z*(.96 if size.z > 2.5 else 1)), lens)
    ground = floor()
    if lo.z < -.3:
        ground.location.z = lo.z
    sc.render.filepath = str(SHOTS/f"{name}{'_'+turn if turn else ''}.jpg")
    bpy.ops.render.render(write_still=True)
    for o in [*objs, ground]:
        bpy.data.objects.remove(o, do_unlink=True)


light()
for name in filter(None, options.get("shot", "").split(",")):
    shot(name)
if "scene" in options:
    import showcase
    showcase.render(options["scene"], place, camera, floor, sc, SHOTS, g)
if "export" in args or "blend" in args:
    for key in g.parts:
        model(key)
        if "export" in args:
            export(key)
    data = dict(materials={k: m[1] for k, m in materials.items()}, assets=meta)
    (EXPORT/"layout.json").write_text(json.dumps(data, indent=1))
    print("SLUISDORP assets", len(meta), "materials", len(materials), "tris", sum(v["tris"] for v in meta.values()), flush=True)
if "blend" in args:
    import library
    library.save(sc, g, meta, place, HERE/"Sluisdorp.blend")
