"""Run via Blender 5.3 in background from the project root. See README.md."""
import json
from math import radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa")]
import surfaces
import meshes as finish
import road
import district

OUT = HERE.parents[2] / "CallOfProMod/Saved/Crash"
EXPORT = OUT / "Export"
EXPORT.mkdir(exist_ok=True,parents=True)
options = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
g = district.build()

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Crash"
sc.unit_settings.system = "METRIC"
bpy.context.preferences.filepaths.save_version = 0


def surface(key):
    spec = g.materials[key]
    kind = spec[1]
    generator = road if key=="asphalt" else surfaces
    if "reuse" in options and (EXPORT/("T_"+key+".png")).exists():
        normal = (EXPORT/("T_"+key+"_N.png")).exists()
    else:
        normal = generator.create(EXPORT,key,spec)
    if kind == "sky" and "reuse" not in options:
        # Cool, washed-out afternoon haze above the roofline.
        img = bpy.data.images.load(str(EXPORT/"T_sky.png"))
        rgb = np.empty(len(img.pixels),dtype="f")
        img.pixels.foreach_get(rgb)
        rgb = rgb.reshape(-1,4)
        luma = rgb[:,:3].mean(axis=1)
        rgb[:,:3] = luma[:,None] * np.array([.88,1.0,.95])
        img.pixels.foreach_set(rgb.ravel())
        img.save()
        bpy.data.images.remove(img)
    mat = bpy.data.materials.new(name=key)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bs = nodes.get("Principled BSDF")
    def texture(suffix, slot):
        node = nodes.new("ShaderNodeTexImage")
        node.location = (-890, slot)
        node.image = bpy.data.images.load(str(EXPORT/("T_"+key+suffix+".png")))
        node.image.pack()
        node.image.filepath = "//Textures/"+node.image.name
        node.image.packed_files[0].filepath = node.image.filepath
        return node

    rough = {"glass":.28, "metal":.64, "tarp":.58, "paint":.42}.get(kind,.9)
    bs.inputs["Roughness"].default_value = rough
    mat.diffuse_color = [*(float(c/255)**2.2 for c in bytes.fromhex(spec[0].strip("#"))),1]
    paint = texture("",320)
    if kind == "sky" or key in ("coal","glow"):
        emit = nodes.new("ShaderNodeEmission")
        emit.inputs["Strength"].default_value = 2.8 if kind=="sky" else 8.0
        links.new(paint.outputs[0],emit.inputs[0])
        links.new(emit.outputs[0],nodes.get("Material Output").inputs[0])
    else:
        links.new(paint.outputs[0],bs.inputs["Base Color"])
    if normal:
        n = texture("_N",-60)
        n.image.colorspace_settings.name = "Non-Color"
        flip = nodes.new("ShaderNodeVectorMath")
        flip.operation = "MULTIPLY_ADD"
        flip.inputs[1].default_value = (1,-1,1)
        flip.inputs[2].default_value = (0,1,0)
        flip.location = (-570,-60)
        bump = nodes.new("ShaderNodeNormalMap")
        bump.location = (-370,-60)
        links.new(n.outputs[0],flip.inputs[0])
        links.new(flip.outputs[0],bump.inputs["Color"])
        links.new(bump.outputs[0],bs.inputs["Normal"])
    return mat, dict(bump=normal, rough=rough, sky=kind=="sky", two_sided=key not in culled)


culled = finish.one_sided(g.parts)
materials = {key:surface(key) for key in sorted({m for p in g.parts.values() for m in p["slots"]})}
meshes = {}
meta = {}
for key, part in g.parts.items():
    mesh = bpy.data.meshes.new("SM_"+key)
    # Adjacent mouldings and body panels sometimes share an end cap. Keep one
    # face per vertex set, with its original material and loop UVs intact.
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
    mesh.from_pydata(part["verts"],[],faces)
    for slot in part["slots"]:
        mesh.materials.append(materials[slot][0])
    mesh.polygons.foreach_set("material_index",np.array(indices,dtype="i"))
    uv = mesh.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv",np.array(coords,dtype="f").ravel())
    if mesh.validate(verbose=False):
        raise ValueError(f"{key} invalid geometry")
    mesh.update()
    finish.smooth(mesh)
    meshes[key] = mesh
    coords = np.array(part["verts"])
    meta[key] = dict(group=part["group"], slots=part["slots"], boxes=part["boxes"],
                     lo=coords.min(0).tolist(), hi=coords.max(0).tolist(), tris=len(mesh.loop_triangles))
    obj = bpy.data.objects.new(mesh.name,mesh)
    sc.collection.objects.link(obj)
    collision = []
    for i, (center, size, angle) in enumerate(part["boxes"]):
        bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=(0,0,radians(angle)))
        hull = bpy.context.object
        hull.name = f"UBX_{mesh.name}_{i:02d}"
        hull.scale = size
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        collision.append(hull)
    for hull in collision:
        hull.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(EXPORT/(mesh.name+".fbx")), use_selection=True,
            axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True,
            apply_scale_options="FBX_SCALE_NONE", bake_anim=False, use_mesh_modifiers=False,
            mesh_smooth_type="FACE", object_types={"MESH"}, path_mode="STRIP")
    bpy.data.objects.remove(obj,do_unlink=True)
    for hull in collision:
        bpy.data.objects.remove(hull,do_unlink=True)

data = dict(materials={k:m[1] for k,m in materials.items()}, assets=meta,
            layout=g.layout, cameras=district.CAMERAS, starts=district.STARTS)
(EXPORT/"layout.json").write_text(json.dumps(data,indent=2))
print("KIT assets",len(meta),"placed",len(g.layout),"materials",len(materials),
      "world tris",sum(meta[n]["tris"] for n,_,_ in g.layout),flush=True)

collections = {}
for key, pos, yaw in g.layout:
    group = meta[key]["group"]
    if group not in collections:
        collections[group] = bpy.data.collections.new(group)
        sc.collection.children.link(collections[group])
    obj = bpy.data.objects.new(key,meshes[key])
    collections[group].objects.link(obj)
    obj.location = pos
    obj.rotation_euler.z = radians(yaw)
    if key == "Sky":
        obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
        obj.display_type = "WIRE"

sc.world = bpy.data.worlds.new("Haze")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (.56,.78,1,1)
bg.inputs[1].default_value = .91
bpy.ops.object.light_add(type="SUN",location=(0,0,21))
sun = bpy.context.object
sun.name = "Late sun"
sun.rotation_euler = Vector((-.59,.66,-1.2)).to_track_quat("-Z","Y").to_euler()
sun.data.energy = 4.9
sun.data.angle = radians(3.2)
sun.data.color = (1,.97,.82)
for level in (3.5, 6.92):
    bpy.ops.object.light_add(type="POINT", location=(9.4,2.37,level+2.6))
    lamp = bpy.context.object
    lamp.name = "Cafe ceiling"
    lamp.data.energy = 68
    lamp.data.shadow_soft_size = .47
    lamp.data.color = (.79,.93,1)

cameras = []
for name, pos, yaw, pitch, fov in district.CAMERAS:
    cam = bpy.data.cameras.new(name)
    cam.angle = radians(fov)
    cam.clip_end = 450
    ob = bpy.data.objects.new(name, cam)
    sc.collection.objects.link(ob)
    ob.location = pos
    ob.rotation_euler = (radians(90+pitch),0,radians(yaw-90))
    cameras.append(ob)
cameras[-1].data.type = "ORTHO"
cameras[-1].data.ortho_scale = 145
sc.camera = cameras[0]
sc.render.engine = "CYCLES"
sc.cycles.samples = 20
sc.cycles.max_bounces = 4
sc.cycles.use_denoising = True
sc.render.use_persistent_data = True
sc.render.resolution_x = 1920
sc.render.resolution_y = 1080
sc.view_settings.look = "AgX - Medium High Contrast"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = "MATERIAL"
def portable_paths():
    # Blender serializes the unused bytes of its fixed-size path buffers.
    # Clear absolute load paths and the default file browser directory.
    for image in bpy.data.images:
        if image.packed_file:
            relative = "//Textures/" + image.name
            image.filepath_raw = "/" * 1023
            image.filepath_raw = relative
            for entry in image.packed_files:
                entry.filepath = "/" * 1023
                entry.filepath = relative
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"/" * 767
                    space.params.directory = b"//"


portable_paths()
sc.render.filepath = "//Crash_"
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/"Crash.blend"), compress=True, relative_remap=False)
if "render" in options:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type=="OPTIX"
        if any(d.use for d in prefs.devices):
            sc.cycles.device = "GPU"
    except TypeError:
        pass
    if "draft" in options:
        sc.render.resolution_percentage = 60
        sc.cycles.samples = 4
    for cam in cameras:
        if "quick" in options and cam.name not in ("01_Wreck", "02_Garden", "09_Tail", "Plan"):
            continue
        sc.camera = cam
        print("View",cam.name,flush=True)
        sc.render.filepath = str(OUT/("Blender_"+cam.name+".png"))
        bpy.ops.render.render(write_still=True)
