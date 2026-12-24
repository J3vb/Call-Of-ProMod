"""Build, export and picture the harbour set. Run with Blender's Python (bpy 4.3 or Blender 5.3) from the repo root:
python ArtSource/Environments/Haven/studio.py -- [export] [blend] [shots=Name,Name|all] [scene=view,view|all] [out=FOLDER] [draft]
"""
import json
from math import radians
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa"), str(HERE.parent/"Crash")]
import kit
import meshes as finish
import surfaces

MODULES = ("freight", "yard", "quay", "plant", "buildings", "fences")
words = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
options = dict(w.partition("=")[::2] for w in words)
OUT = Path(options.get("out") or HERE.parents[2]/"CallOfProMod/Saved/Haven").resolve()
EXPORT = OUT/"Export"
EXPORT.mkdir(parents=True, exist_ok=True)

g = kit.Harbour()
for name in MODULES:
    if (HERE/(name+".py")).exists():
        __import__(name).build(g)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Haven"
sc.unit_settings.system = "METRIC"
bpy.context.preferences.filepaths.save_version = 0
culled = finish.one_sided(g.parts)
ROUGH = {"glass": .28, "metal": .64, "tarp": .58, "paint": .42}


def surface(key):
    spec = g.materials[key]
    base, normal = EXPORT/f"T_{key}.png", EXPORT/f"T_{key}_N.png"
    stamp = EXPORT/f"T_{key}.txt"
    if not base.exists() or not stamp.exists() or stamp.read_text() != repr(spec):
        surfaces.create(EXPORT, key, spec)
        stamp.write_text(repr(spec))
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    rough = ROUGH.get(spec[1], .9)
    shader.inputs["Roughness"].default_value = rough
    mat.diffuse_color = [*(float(c/255)**2.2 for c in bytes.fromhex(spec[0].strip("#"))), 1]

    def texture(path):
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(path))
        if "blend" in options:
            node.image.pack()
            node.image.filepath = "//Textures/"+path.name
            node.image.packed_files[0].filepath = node.image.filepath
        return node
    links.new(texture(base).outputs[0], shader.inputs["Base Color"])
    if normal.exists():
        image = texture(normal)
        image.image.colorspace_settings.name = "Non-Color"
        flip = nodes.new("ShaderNodeVectorMath")
        flip.operation = "MULTIPLY_ADD"
        flip.inputs[1].default_value = (1, -1, 1)
        flip.inputs[2].default_value = (0, 1, 0)
        bump = nodes.new("ShaderNodeNormalMap")
        links.new(image.outputs[0], flip.inputs[0])
        links.new(flip.outputs[0], bump.inputs["Color"])
        links.new(bump.outputs[0], shader.inputs["Normal"])
    return mat, dict(bump=normal.exists(), rough=rough, sky=False, two_sided=key not in culled)


materials = {key: surface(key) for key in sorted({m for p in g.parts.values() for m in p["slots"]} | {"quay", "tar"})}
meshes, meta = {}, {}
for key, part in g.parts.items():
    faces, ids, coords, used, offset = [], [], [], set(), 0
    for face, slot in zip(part["faces"], part["ids"], strict=True):
        signature = tuple(sorted(face))
        if signature not in used:
            used.add(signature)
            faces.append(face)
            ids.append(slot)
            coords.extend(part["uv"][offset:offset+len(face)])
        offset += len(face)
    mesh = bpy.data.meshes.new("SM_"+key)
    mesh.from_pydata(part["verts"], [], faces)
    for slot in part["slots"]:
        mesh.materials.append(materials[slot][0])
    mesh.polygons.foreach_set("material_index", np.array(ids, dtype="i"))
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(coords, dtype="f").ravel())
    if mesh.validate(verbose=False):
        raise ValueError(f"{key} has invalid geometry")
    mesh.update()
    finish.smooth(mesh)
    points = np.array(part["verts"])
    meshes[key] = mesh
    meta[key] = dict(group=part["group"], slots=part["slots"], boxes=part["boxes"], lo=points.min(0).tolist(),
                     hi=points.max(0).tolist(), tris=len(mesh.loop_triangles))


def export(key):
    mesh = meshes[key]
    obj = bpy.data.objects.new(mesh.name, mesh)
    sc.collection.objects.link(obj)
    hulls = []
    for i, (center, size, angle) in enumerate(g.parts[key]["boxes"]):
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
    bpy.ops.export_scene.fbx(filepath=str(EXPORT/(mesh.name+".fbx")), use_selection=True, axis_forward="-Y",
                             axis_up="Z", global_scale=1, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
                             bake_anim=False, use_mesh_modifiers=False, mesh_smooth_type="FACE",
                             object_types={"MESH"}, path_mode="STRIP")
    for item in (obj, *hulls):
        bpy.data.objects.remove(item, do_unlink=True)


if "export" in options:
    for key in meshes:
        export(key)
    (EXPORT/"set.json").write_text(json.dumps(dict(materials={k: m[1] for k, m in materials.items()}, assets=meta), indent=2))
print("HAVEN models", len(meta), "materials", len(materials), "triangles", sum(m["tris"] for m in meta.values()), flush=True)
for key, m in meta.items():
    size = "x".join(f"{b-a:.1f}" for a, b in zip(m["lo"], m["hi"]))
    print(f"  {key} {size} tris={m['tris']} hulls={len(m['boxes'])}")


def light():
    world = bpy.data.worlds.new("Haze")
    sc.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    sky = nodes["Background"]
    sky.inputs[0].default_value = (.56, .78, 1, 1)
    sky.inputs[1].default_value = .91
    haze, mix, path = nodes.new("ShaderNodeBackground"), nodes.new("ShaderNodeMixShader"), nodes.new("ShaderNodeLightPath")
    haze.inputs[0].default_value = (.66, .72, .69, 1)
    links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    links.new(sky.outputs[0], mix.inputs[1])
    links.new(haze.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["World Output"].inputs[0])
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle, sun.color = 4.9, radians(3.2), (1, .97, .82)
    lamp = bpy.data.objects.new("Sun", sun)
    sc.collection.objects.link(lamp)
    lamp.rotation_euler = Vector((-.59, .66, -1.2)).to_track_quat("-Z", "Y").to_euler()
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 6 if "draft" in options else 16
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = True
    sc.render.use_persistent_data = True
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92


def camera(name, where, target, lens):
    data = bpy.data.cameras.new(name)
    data.lens, data.clip_end = lens, 900
    obj = bpy.data.objects.new(name, data)
    sc.collection.objects.link(obj)
    obj.location = where
    obj.rotation_euler = (Vector(target)-Vector(where)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = obj


def water():
    """Only for pictures. The game needs its own water surface."""
    mat = bpy.data.materials.new("Water")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (.022, .04, .04, 1)
    shader.inputs["Roughness"].default_value = .12
    noise, bump = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump")
    where = nodes.new("ShaderNodeTexCoord")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .9, 5
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .5, .25
    links.new(where.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs[0], bump.inputs["Height"])
    links.new(bump.outputs[0], shader.inputs["Normal"])
    return mat


def plane(mat, z, x0, x1, y0, y1):
    mesh = bpy.data.meshes.new("Ground")
    mesh.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
    scale = g.materials[mat][2] if mat != "Water" else 1
    mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", [c/scale for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)) for c in p])
    mesh.materials.append(materials[mat][0] if mat != "Water" else water())
    obj = bpy.data.objects.new("Ground", mesh)
    sc.collection.objects.link(obj)
    return obj


def still(path, width, height):
    sc.render.resolution_x, sc.render.resolution_y = width, height
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


if "shots" in options:
    # One picture per model, from the same angle, on the same floor.
    light()
    wanted = options["shots"].split(",")
    import scene
    # Buildings and the crane also get a picture as a whole.
    subjects = {key.removeprefix(kit.PREFIX): [key] for key in meta}
    subjects |= {name: [f"{kit.PREFIX}{name}_{part}" for part in parts] for name, parts in scene.WHOLE.items()}
    for short, keys in subjects.items():
        if wanted != ["all"] and short not in wanted:
            continue
        shown = []
        for key in keys:
            shown.append(bpy.data.objects.new(key, meshes[key]))
            sc.collection.objects.link(shown[-1])
        lo, hi = (Vector([pick(meta[key][side][k] for key in keys) for k in range(3)]) for side, pick in (("lo", min), ("hi", max)))
        ground = plane("tar", min(0, lo.z)-.002, -150, 150, -150, 150)
        mid = (lo+hi)/2
        lens = 45
        eye = Vector((-.62, -1, .42)).normalized()
        if short in scene.EYES:
            eye = Vector(scene.EYES[short]).normalized()
        # Fit the bounding box exactly.
        side = eye.cross(Vector((0, 0, 1))).normalized()
        up = side.cross(eye)
        reach = 0
        for i in range(8):
            p = Vector([(lo, hi)[i >> k & 1][k] for k in range(3)])-mid
            reach = max(reach, p.dot(eye)+max(abs(p.dot(side))*lens/18, abs(p.dot(up))*lens/13.5)*1.08)
        camera(short, mid+eye*reach, mid, lens)
        still(OUT/"shots"/(short+".jpg"), *((560, 420) if "draft" in options else (960, 720)))
        for obj in (*shown, ground):
            bpy.data.objects.remove(obj, do_unlink=True)

if "scene" in options or "blend" in options:
    import scene
    if not sc.world:
        light()
    if "scene" in options:
        scene.place(g)
        for key, pos, yaw in g.layout:
            obj = bpy.data.objects.new(key, meshes[key])
            sc.collection.objects.link(obj)
            obj.location = pos
            obj.rotation_euler.z = radians(yaw)
        scene.ground(plane)
        for spot in scene.LAMPS:
            data = bpy.data.lights.new("Lamp", "POINT")
            data.energy, data.shadow_soft_size, data.color = 320, .4, (1, .9, .74)
            lamp = bpy.data.objects.new("Lamp", data)
            sc.collection.objects.link(lamp)
            lamp.location = spot
        for name, (where, target, lens) in scene.VIEWS.items():
            if options["scene"] in ("", "all") or name in options["scene"].split(","):
                camera(name, where, target, lens)
                still(OUT/f"scene_{name}.jpg", *((960, 540) if "draft" in options else (1920, 1080)))
    else:
        # Asset library: every model stands apart, sorted into collections.
        x = y = row = 0
        group = None
        for key, m in sorted(meta.items(), key=lambda i: i[1]["group"]):
            if m["group"] != group or x > 90:
                x, y, row = 0, y+row+4, 0
            group = m["group"]
            home = bpy.data.collections.get(group)
            if not home:
                home = bpy.data.collections.new(group)
                sc.collection.children.link(home)
            obj = bpy.data.objects.new(key, meshes[key])
            home.objects.link(obj)
            obj.location = x-m["lo"][0], y-m["lo"][1], 0
            obj.asset_mark()
            x += m["hi"][0]-m["lo"][0]+2
            row = max(row, m["hi"][1]-m["lo"][1])
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"Haven.blend"), compress=True, relative_remap=False)
