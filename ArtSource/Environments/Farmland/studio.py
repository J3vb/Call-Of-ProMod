"""Build the Farmland set with Blender 5.3 or `pip install bpy`. See README.md.

python studio.py -- [render] [export] [only=Barn,Tractor] [views=name,name] [samples=N] [width=N] [out=DIR]
"""
import json
from math import radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa")]
import kit
import materials as paint
import meshes as finish
import catalogue

options = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
settings = dict(o.split("=", 1) for o in options if "=" in o)
OUT = Path(settings.get("out", HERE.parents[2]/"CallOfProMod/Saved/Farmland")).resolve()
EXPORT = OUT/"Export"
EXPORT.mkdir(exist_ok=True, parents=True)
PREFIX = kit.PREFIX
views = [v for v in catalogue.VIEWS if "views" not in settings or v["name"] in settings["views"].split(",")]
wanted = {PREFIX+n for v in views for n, *_ in v["place"]} if "views" in settings else None

g = kit.Farm()
catalogue.build(g, wanted)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Farmland"
sc.unit_settings.system = "METRIC"
bpy.context.preferences.filepaths.save_version = 0


def surface(key):
    spec = g.materials[key]
    name = PREFIX+key
    file, relief = EXPORT/f"T_{name}.png", EXPORT/f"T_{name}_N.png"
    stamp = EXPORT/f"T_{name}.txt"
    if not (stamp.exists() and stamp.read_text() == repr(spec) and "fresh" not in options):
        file.unlink(missing_ok=True)
        relief.unlink(missing_ok=True)
        paint.create(EXPORT, name, spec)
        stamp.write_text(repr(spec))
    normal = relief.exists()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = nodes.get("Principled BSDF")

    def texture(path, slot):
        node = nodes.new("ShaderNodeTexImage")
        node.location = (-890, slot)
        node.image = bpy.data.images.load(str(path))
        node.image.pack()
        node.image.filepath = "//Textures/"+path.name
        node.image.packed_files[0].filepath = node.image.filepath
        return node

    rough = paint.ROUGH.get(spec[1], .9)
    bs.inputs["Roughness"].default_value = rough
    mat.diffuse_color = [*(float(c/255)**2.2 for c in bytes.fromhex(spec[0].strip("#"))), 1]
    links.new(texture(file, 320).outputs[0], bs.inputs["Base Color"])
    if normal:
        n = texture(relief, -60)
        n.image.colorspace_settings.name = "Non-Color"
        flip = nodes.new("ShaderNodeVectorMath")
        flip.operation = "MULTIPLY_ADD"
        flip.inputs[1].default_value = (1, -1, 1)
        flip.inputs[2].default_value = (0, 1, 0)
        flip.location = (-570, -60)
        bump = nodes.new("ShaderNodeNormalMap")
        bump.location = (-370, -60)
        links.new(n.outputs[0], flip.inputs[0])
        links.new(flip.outputs[0], bump.inputs["Color"])
        links.new(bump.outputs[0], bs.inputs["Normal"])
    return mat, dict(bump=normal, rough=rough, two_sided=key not in culled)


culled = finish.one_sided(g.parts)
mats = {key: surface(key) for key in sorted({m for p in g.parts.values() for m in p["slots"]})}
meshes, meta = {}, {}
for key, part in g.parts.items():
    mesh = bpy.data.meshes.new("SM_"+key)
    faces, indices, coords, used = [], [], [], set()
    offset = 0
    for face, slot in zip(part["faces"], part["ids"], strict=True):
        signature = tuple(sorted(face))
        if signature not in used:
            used.add(signature)
            faces.append(face)
            indices.append(slot)
            coords.extend(part["uv"][offset:offset+len(face)])
        offset += len(face)
    mesh.from_pydata(part["verts"], [], faces)
    for slot in part["slots"]:
        mesh.materials.append(mats[slot][0])
    mesh.polygons.foreach_set("material_index", np.array(indices, dtype="i"))
    uv = mesh.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", np.array(coords, dtype="f").ravel())
    if mesh.validate(verbose=False):
        raise ValueError(f"{key} invalid geometry")
    mesh.update()
    finish.smooth(mesh)
    meshes[key] = mesh
    v = np.array(part["verts"])
    meta[key] = dict(group=part["group"], slots=part["slots"], boxes=part["boxes"], hulls=part["hulls"],
                     lo=v.min(0).tolist(), hi=v.max(0).tolist(), tris=len(mesh.loop_triangles))
    print(f"{key:42} {meta[key]['tris']:8} tris {len(part['boxes'])+len(part['hulls']):4} hulls", flush=True)


def export(key):
    part, mesh = g.parts[key], meshes[key]
    obj = bpy.data.objects.new(mesh.name, mesh)
    sc.collection.objects.link(obj)
    hulls = []
    for i, (center, size, angle) in enumerate(part["boxes"]):
        c, s = np.cos(radians(angle)), np.sin(radians(angle))
        pts = [(center[0]+x*c-y*s, center[1]+x*s+y*c, center[2]+z) for z in (-size[2]/2, size[2]/2)
               for x, y in ((-size[0]/2, -size[1]/2), (size[0]/2, -size[1]/2), (size[0]/2, size[1]/2), (-size[0]/2, size[1]/2))]
        hull = bpy.data.meshes.new("hull")
        hull.from_pydata(pts, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        hulls.append(bpy.data.objects.new(f"UBX_{mesh.name}_{i:02d}", hull))
    import bmesh
    for i, pts in enumerate(part["hulls"]):
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        found = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=list({e for e in found["geom_interior"]+found["geom_unused"] if isinstance(e, bmesh.types.BMVert)}), context="VERTS")
        hull = bpy.data.meshes.new("hull")
        bm.to_mesh(hull)
        bm.free()
        hulls.append(bpy.data.objects.new(f"UCX_{mesh.name}_{i:02d}", hull))
    for o in hulls:
        sc.collection.objects.link(o)
        o.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=str(EXPORT/(mesh.name+".fbx")), use_selection=True, axis_forward="-Y", axis_up="Z",
                             global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", bake_anim=False,
                             use_mesh_modifiers=False, mesh_smooth_type="FACE", object_types={"MESH"}, path_mode="STRIP")
    for o in hulls:
        old = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(old)
    bpy.data.objects.remove(obj, do_unlink=True)


if "export" in options:
    for key in g.parts:
        export(key)
    (EXPORT/"layout.json").write_text(json.dumps(dict(materials={k: m[1] for k, m in mats.items()}, assets=meta), indent=1))
print("KIT assets", len(meta), "materials", len(mats), "tris", sum(m["tris"] for m in meta.values()), flush=True)

# The light of Crash, with its pale haze behind the models.
world = sc.world = bpy.data.worlds.new("Haze")
world.use_nodes = True
n, l = world.node_tree.nodes, world.node_tree.links
bg = n["Background"]
bg.inputs[0].default_value, bg.inputs[1].default_value = (.56, .78, 1, 1), .91
seen, mix, path = n.new("ShaderNodeBackground"), n.new("ShaderNodeMixShader"), n.new("ShaderNodeLightPath")
seen.inputs[0].default_value = (.66, .72, .69, 1)
l.new(path.outputs["Is Camera Ray"], mix.inputs[0])
l.new(bg.outputs[0], mix.inputs[1])
l.new(seen.outputs[0], mix.inputs[2])
l.new(mix.outputs[0], n["World Output"].inputs[0])
lamp = bpy.data.lights.new("Late sun", "SUN")
lamp.energy, lamp.angle, lamp.color = 4.9, radians(3.2), (1, .97, .82)
sun = bpy.data.objects.new("Late sun", lamp)
sc.collection.objects.link(sun)
sun.rotation_euler = Vector((-.59, .66, -1.2)).to_track_quat("-Z", "Y").to_euler()

sc.render.engine = "CYCLES"
sc.cycles.samples = int(settings.get("samples", 24))
sc.cycles.max_bounces = 4
sc.cycles.use_denoising = True
sc.render.use_persistent_data = True
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 92

if "blend" in options:
    # One collection per group, laid out in rows, every model marked as an asset.
    x = y = row = 0
    groups = {}
    for key in g.order:
        spec = meta[key]
        if spec["group"] not in groups:
            groups[spec["group"]] = bpy.data.collections.new(PREFIX+spec["group"])
            sc.collection.children.link(groups[spec["group"]])
            x, y, row = 0, y+row+4, 0
        w, d = spec["hi"][0]-spec["lo"][0], spec["hi"][1]-spec["lo"][1]
        if x+w > 90:
            x, y, row = 0, y+row+2, 0
        obj = bpy.data.objects.new(key, meshes[key])
        groups[spec["group"]].objects.link(obj)
        obj.location = (x-spec["lo"][0], y-spec["lo"][1], 0)
        obj.asset_mark()
        x, row = x+w+2, max(row, d)
    for image in bpy.data.images:
        if image.packed_file:
            relative = "//Textures/"+image.name
            image.filepath_raw = "/"*1023
            image.filepath_raw = relative
            for entry in image.packed_files:
                entry.filepath = "/"*1023
                entry.filepath = relative
    sc.render.filepath = "//Farmland_"
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"Farmland.blend"), compress=True, relative_remap=False)
    for c in groups.values():
        bpy.data.collections.remove(c)
    for o in list(bpy.data.objects):
        if o.type == "MESH":
            bpy.data.objects.remove(o, do_unlink=True)

if "render" in options:
    key = "meadow"
    base = (mats.get(key) or surface(key))[0]
    ground = bpy.data.meshes.new("Preview ground")
    r = 400
    ground.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)])
    ground.materials.append(base)
    ground.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([(-r/6, -r/6), (r/6, -r/6), (r/6, r/6), (-r/6, r/6)], dtype="f").ravel())
    floor = bpy.data.objects.new("Preview ground", ground)
    sc.collection.objects.link(floor)
    width = int(settings.get("width", 1600))
    for view in views:
        placed = []
        for name, x, y, *rest in view["place"]:
            yaw, z = (rest+[0, 0])[:2]
            o = bpy.data.objects.new(name, meshes[PREFIX+name])
            sc.collection.objects.link(o)
            o.location = (x, y, z)
            o.rotation_euler.z = radians(yaw)
            placed.append(o)
        floor.location.z = view.get("ground", 0)
        cam = bpy.data.cameras.new(view["name"])
        cam.lens, cam.clip_end = view.get("lens", 28), 900
        ob = bpy.data.objects.new(view["name"], cam)
        sc.collection.objects.link(ob)
        a, b = Vector(view["eye"]), Vector(view["look"])
        ob.location, ob.rotation_euler = a, (b-a).to_track_quat("-Z", "Y").to_euler()
        sc.camera = ob
        sc.render.resolution_x, sc.render.resolution_y = width, round(width*view.get("ratio", 9/16))
        sc.view_settings.exposure = view.get("exposure", 0)
        sc.render.filepath = str(OUT/f"{view['name']}.jpg")
        print("View", view["name"], flush=True)
        bpy.ops.render.render(write_still=True)
        for o in placed:
            bpy.data.objects.remove(o, do_unlink=True)
