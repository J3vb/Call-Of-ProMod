"""Export every Kalkberg model for Unreal and save the editable kit. See README.md.

blender -b --factory-startup --python-exit-code 1 -P ArtSource/Environments/Kalkberg/studio.py
"""
import json
import sys
from math import radians
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import kit
import meshes as finish
import surfaces
import wash

OUT = HERE.parents[2]/"CallOfProMod/Saved/Kalkberg/Export"
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.name = "Kalkberg"; sc.unit_settings.system = "METRIC"; bpy.context.preferences.filepaths.save_version = 0
g = kit.build(); P = kit.PREFIX
culled = finish.one_sided(g.parts); materials, props = {}, {}
for key in sorted({s for p in g.parts.values() for s in p["slots"]}):
    spec = g.materials[key]; rough = {"glass": .28, "metal": .64, "tarp": .7, "paint": .5}.get(spec[1], .92)
    bump = bool((wash if key in kit.WASHED else surfaces).create(OUT, P+key, spec))
    m = bpy.data.materials.new(P+key); n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    m.diffuse_color = [*(float(c/255)**2.2 for c in bytes.fromhex(spec[0][1:])), 1]
    def texture(suffix):
        t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(OUT/f"T_{P}{key}{suffix}.png")); t.image.pack(); return t
    l.new(texture("").outputs[0], b.inputs["Base Color"])
    if bump:
        t = texture("_N"); t.image.colorspace_settings.name = "Non-Color"
        v = n.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = (1, -1, 1); v.inputs[2].default_value = (0, 1, 0)
        q = n.new("ShaderNodeNormalMap"); l.new(t.outputs[0], v.inputs[0]); l.new(v.outputs[0], q.inputs["Color"]); l.new(q.outputs[0], b.inputs["Normal"])
    materials[key] = m; props[P+key] = dict(bump=bump, rough=rough, two_sided=key not in culled)

meta, meshes = {}, {}
for key, part in g.parts.items():
    name = "SM_"+P+key; me = bpy.data.meshes.new(name); faces, ids, uv, used, o = [], [], [], set(), 0
    for f, s in zip(part["faces"], part["ids"], strict=True):
        q = tuple(sorted(f))
        # Cloth has its own inside. Only true duplicates share a vertex set.
        if q not in used: used.add(q); faces.append(f); ids.append(s); uv.extend(part["uv"][o:o+len(f)])
        o += len(f)
    me.from_pydata(part["verts"], [], faces)
    for s in part["slots"]: me.materials.append(materials[s])
    me.polygons.foreach_set("material_index", np.array(ids, dtype="i")); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uv, dtype="f").ravel())
    if me.validate(verbose=False): raise ValueError(key+" invalid geometry")
    me.update(); finish.smooth(me); me.calc_loop_triangles(); v = np.array(part["verts"]); meshes[key] = me
    meta[P+key] = dict(slots=[P+s for s in part["slots"]], boxes=len(part["boxes"]), lo=v.min(0).tolist(), hi=v.max(0).tolist(), tris=len(me.loop_triangles))
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); hulls = []
    for i, (center, size, angle) in enumerate(part["boxes"]):
        bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=(0, 0, radians(angle))); h = bpy.context.object; h.name = f"UBX_{name}_{i:02d}"; h.scale = size
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); hulls.append(h)
    for h in hulls: h.select_set(True)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=str(OUT/(name+".fbx")), use_selection=True, axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                             bake_anim=False, use_mesh_modifiers=False, mesh_smooth_type="FACE", object_types={"MESH"}, path_mode="STRIP")
    for h in hulls+[ob]: bpy.data.objects.remove(h, do_unlink=True)
(OUT/"kit.json").write_text(json.dumps(dict(materials=props, assets=meta, sets={P+k: [P+p for p in v] for k, v in g.sets.items()}), indent=1))

# One labelled row per kind in the editable file. Parts of a house share a pivot.
x, y, deep, group = 0, 0, 0, None
for name, parts in g.sets.items():
    lo = np.min([meta[P+k]["lo"] for k in parts], 0); hi = np.max([meta[P+k]["hi"] for k in parts], 0); kind = g.parts[parts[0]]["group"]
    if kind != group or x > 60: x, y, deep = 0, y-deep-3, 0
    if kind != group: group = kind; folder = bpy.data.collections.new(kind); sc.collection.children.link(folder)
    deep = max(deep, hi[1]-lo[1])
    for k in parts: ob = bpy.data.objects.new(P+k, meshes[k]); folder.objects.link(ob); ob.location = (x-lo[0], y-hi[1], 0); ob.asset_mark()
    x += hi[0]-lo[0]+2
for image in bpy.data.images:
    if image.packed_file:
        relative = "//Textures/"+image.name; image.filepath_raw = "/"*1023; image.filepath_raw = relative
        for entry in image.packed_files: entry.filepath = "/"*1023; entry.filepath = relative
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"Kalkberg.blend"), compress=True, relative_remap=False)
print("KALKBERG", len(g.sets), "models", len(meta), "meshes", len(props), "materials", sum(m["tris"] for m in meta.values()), "tris", flush=True)
