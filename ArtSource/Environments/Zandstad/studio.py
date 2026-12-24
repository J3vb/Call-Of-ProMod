"""Catalogue pictures and exports of Zandstad, in the light of our Crash.
Run with Blender 5.3 or its Python module. See README.md."""
import sys, json
from math import radians, tan
from pathlib import Path
import bpy, numpy as np
from mathutils import Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
import zandstad, surfaces
import meshes as finish
a = sys.argv[sys.argv.index("--")+1:]; OUT = Path(a[0]); TEX = OUT/"Textures"; TEX.mkdir(parents=True, exist_ok=True); N = int(a[1]); todo = a[2]
g = zandstad.build(); culled = finish.one_sided(g.parts); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def surface(key):
    spec = g.materials[key]; f = TEX/f"T_{key}.png"
    if not f.exists(): surfaces.create(TEX, key, spec)
    m = bpy.data.materials.new(key); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = {"glass": .28, "metal": .64}.get(spec[1], .9)
    t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(f)); l.new(t.outputs[0], b.inputs["Base Color"]); q = TEX/f"T_{key}_N.png"
    if q.exists():
        t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(q)); t.image.colorspace_settings.name = "Non-Color"; v = n.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = (1, -1, 1); v.inputs[2].default_value = (0, 1, 0)
        k = n.new("ShaderNodeNormalMap"); l.new(t.outputs[0], v.inputs[0]); l.new(v.outputs[0], k.inputs["Color"]); l.new(k.outputs[0], b.inputs["Normal"])
    return m
mats = {k: surface(k) for k in sorted({s for p in g.parts.values() for s in p["slots"]} | {"ground"})}; meshes, info = {}, {}
for key, p in g.parts.items():
    faces, ids, uv, used, o = [], [], [], set(), 0
    for f, s in zip(p["faces"], p["ids"]):
        q = tuple(sorted(f))
        if q not in used: used.add(q); faces.append(f); ids.append(s); uv.extend(p["uv"][o:o+len(f)])
        o += len(f)
    me = bpy.data.meshes.new("SM_"+key); me.from_pydata(p["verts"], [], faces)
    for s in p["slots"]: me.materials.append(mats[s])
    me.polygons.foreach_set("material_index", np.array(ids, dtype="i")); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(uv, dtype="f").ravel()); bad = me.validate(); me.update(); finish.smooth(me); me.calc_loop_triangles(); meshes[key] = me
    v = np.array(p["verts"]); info[key] = dict(slots=p["slots"], size=[round(float(x), 2) for x in v.max(0)-v.min(0)], lo=v.min(0).tolist(), hi=v.max(0).tolist(), tris=len(me.loop_triangles), boxes=len(p["boxes"]), repaired=bad)
specs = {k: dict(bump=(TEX/f"T_{k}_N.png").exists(), rough={"glass": .28, "metal": .64}.get(g.materials[k][1], .9), two_sided=k not in culled) for k in mats}
(OUT/"zandstad.json").write_text(json.dumps(dict(materials=specs, assets=info), indent=1)+"\n"); print("models", len(info), "tris", sum(i["tris"] for i in info.values()), "repaired", [k for k, i in info.items() if i["repaired"]], flush=True)
if "export" in todo:
    (OUT/"FBX").mkdir(exist_ok=True); bare = {k: bpy.data.materials.new("bare_"+k) for k in mats}  # Keep texture paths of this machine out of the files.
    for k in mats: mats[k].name = "full_"+k; bare[k].name = k
    for key, me in meshes.items():
        for i, k in enumerate(g.parts[key]["slots"]): me.materials[i] = bare[k]
    for key, me in meshes.items():
        o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); made = [o]
        for i, (c, s, yaw) in enumerate(g.parts[key]["boxes"]):
            bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=(0, 0, radians(yaw))); h = bpy.context.object; h.name = f"UBX_{me.name}_{i:02d}"; h.scale = s; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); made.append(h)
        for h in made: h.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=str(OUT/"FBX"/(me.name+".fbx")), use_selection=True, axis_forward="-Y", axis_up="Z", apply_scale_options="FBX_SCALE_NONE", bake_anim=False, use_mesh_modifiers=False, mesh_smooth_type="FACE", object_types={"MESH"}, path_mode="STRIP")
        for h in made: bpy.data.objects.remove(h, do_unlink=True)
        for i, k in enumerate(g.parts[key]["slots"]): me.materials[i] = mats[k]
w = bpy.data.worlds.new("Haze"); sc.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; bg = n["Background"]; bg.inputs[0].default_value = (.56, .78, 1, 1); bg.inputs[1].default_value = .91
hz = n.new("ShaderNodeBackground"); hz.inputs[0].default_value = (.66, .72, .69, 1); mx = n.new("ShaderNodeMixShader"); lp = n.new("ShaderNodeLightPath"); l.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); l.new(bg.outputs[0], mx.inputs[1]); l.new(hz.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["World Output"].inputs[0])
s = bpy.data.lights.new("Sun", "SUN"); s.energy = 4.9; s.angle = radians(3.2); s.color = (1, .97, .82); o = bpy.data.objects.new("Sun", s); sc.collection.objects.link(o); o.rotation_euler = Vector((-.59, .66, -1.2)).to_track_quat("-Z", "Y").to_euler()
me = bpy.data.meshes.new("Floor"); k = 90; me.from_pydata([(-k, -k, 0), (k, -k, 0), (k, k, 0), (-k, k, 0)], [], [(0, 1, 2, 3)]); me.materials.append(mats["ground"]); me.uv_layers.new().data.foreach_set("uv", [0, 0, 4, 0, 4, 4, 0, 4]); sc.collection.objects.link(bpy.data.objects.new("Floor", me))
sc.render.engine = "CYCLES"; sc.cycles.samples = N; sc.cycles.max_bounces = 4; sc.cycles.use_denoising = True; sc.render.use_persistent_data = True; sc.view_settings.look = "AgX - Medium High Contrast"; sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
if "GPU" in a:
    pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "OPTIX"; pr.refresh_devices()
    for d in pr.devices: d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"
cam = bpy.data.cameras.new("Cam"); co = bpy.data.objects.new("Cam", cam); sc.collection.objects.link(co); sc.camera = co
def shot(name, p, q, lens, size):
    cam.lens = lens; co.location = p; co.rotation_euler = (Vector(q)-Vector(p)).to_track_quat("-Z", "Y").to_euler(); sc.render.resolution_x, sc.render.resolution_y = size; sc.render.filepath = str(OUT/f"{name}.jpg"); bpy.ops.render.render(write_still=True)
def place(key, x=0, y=0, yaw=0): o = bpy.data.objects.new(key, meshes[key]); sc.collection.objects.link(o); o.location = (x, y, 0); o.rotation_euler.z = radians(yaw); return o
if "cards" in todo:
    sets = [[k] for k in meshes if "HuisOpen" not in k]; sets.insert(2, [k for k in meshes if "HuisOpen" in k])
    for keys in sets:
        obs = [place(k) for k in keys]; lo = np.min([info[k]["lo"] for k in keys], 0); hi = np.max([info[k]["hi"] for k in keys], 0); c = Vector(((lo+hi)/2).tolist()); R = float(np.linalg.norm(hi-lo))/2
        if len(keys) > 1: obs[-1].location.z = 2.6; c.z += 1.2; R *= 1.15
        d = Vector((-.62, -1, .52)).normalized(); shot("kaart-"+keys[0].split("_")[1]+("_"+keys[0].split("_")[2] if len(keys) == 1 and keys[0].count("_") > 1 else ""), c+d*R*2.95, c, 38, (640, 480))
        for o in obs: bpy.data.objects.remove(o)
if "show" in todo:
    for k, x, y, yaw in zandstad.SHOW: place(zandstad.SET+k, x, y, yaw)
    shot("plein", (-3.5, -14.5, 2.1), (1.2, 6, 2.3), 24, (1600, 900)); shot("plein-hoog", (17, -19, 13), (.5, 4, 1), 30, (1600, 900))
