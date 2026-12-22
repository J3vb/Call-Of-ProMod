"""Build the asset library and the Unreal export. Needs Blender 5.3, or Python with bpy 5.3.

Run: blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/MijnNoord/studio.py
"""
import json
from math import radians
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa")]
import bpy
import numpy as np

import build
import kit
import meshes as finish
import scene

EXPORT = HERE.parents[2]/"CallOfProMod/Saved/MijnNoord/Export"
EXPORT.mkdir(parents=True, exist_ok=True)
g = build.kit()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
sc = bpy.context.scene
sc.name = "MijnNoord"
sc.unit_settings.system = "METRIC"
culled = finish.one_sided(g.parts)
keys = sorted({s for p in g.parts.values() for s in p["slots"]})
materials = {k: scene.surface(k, g.materials[k], EXPORT) for k in keys}
data = dict(materials={}, assets={}, sets=g.sets)
for k, (mat, props) in materials.items():
    data["materials"][k] = dict(props, two_sided=k not in culled)
meshes = {}
for name, part in g.parts.items():
    mesh = meshes[name] = scene.mesh_of(name, part, materials)
    obj = bpy.data.objects.new(mesh.name, mesh)
    sc.collection.objects.link(obj)
    hulls = []
    for i, (center, size, angle) in enumerate(part["boxes"]):
        bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=(0, 0, radians(angle)))
        hull = bpy.context.object
        hull.name = f"UBX_{mesh.name}_{i:02d}"
        hull.scale = size
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        hulls.append(hull)
    for hull in hulls:
        hull.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(EXPORT/(mesh.name+".fbx")), use_selection=True, axis_forward="-Y", axis_up="Z",
                             global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", bake_anim=False,
                             use_mesh_modifiers=False, mesh_smooth_type="FACE", object_types={"MESH"}, path_mode="STRIP")
    for ob in (obj, *hulls):
        bpy.data.objects.remove(ob, do_unlink=True)
    v = np.array(part["verts"])
    data["assets"][name] = dict(group=part["group"], slots=part["slots"], boxes=part["boxes"], lo=v.min(0).tolist(),
                                hi=v.max(0).tolist(), tris=len(mesh.loop_triangles))
(EXPORT/"layout.json").write_text(json.dumps(data, indent=2))

# One row per group in the Blender file. The parts of a building stay together under one empty.
rows = {}
for name, parts in g.sets.items():
    rows.setdefault(g.parts[parts[0]]["group"], []).append((name, parts))
y = 0
for group, items in rows.items():
    col = bpy.data.collections.new("MijnNoord "+group)
    sc.collection.children.link(col)
    x = depth = 0
    for name, parts in items:
        box = [np.array([data["assets"][p][k] for p in parts]) for k in ("lo", "hi")]
        lo, hi = box[0].min(0), box[1].max(0)
        root = bpy.data.objects.new(kit.PREFIX+name, None)
        root.empty_display_size = .5
        root.location = (x-lo[0], y-lo[1], 0)
        root.asset_mark()
        root.asset_data.tags.new("MijnNoord")
        root.asset_data.tags.new(group)
        col.objects.link(root)
        for p in parts:
            ob = bpy.data.objects.new("SM_"+p, meshes[p])
            ob.parent = root
            col.objects.link(ob)
        x += hi[0]-lo[0]+2
        depth = max(depth, hi[1]-lo[1])
    y += depth+5
scene.light(sc)
for image in bpy.data.images:
    if image.packed_file:
        # Blender keeps the unused bytes of its path buffers, so blank them first.
        relative = "//Textures/"+image.name
        image.filepath_raw = "/"*1023
        image.filepath_raw = relative
        for entry in image.packed_files:
            entry.filepath = "/"*1023
            entry.filepath = relative
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"MijnNoord.blend"), compress=True, relative_remap=False)
print("MIJNNOORD READY", len(meshes), "models", len(g.sets), "assets", len(materials), "materials", sum(a["tris"] for a in data["assets"].values()), "triangles", flush=True)
