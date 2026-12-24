"""Preview pictures in the light of our Crash. python picture.py OUT NAME[,NAME] [samples] [width] [angle] [reach]"""
import os
import sys
from math import cos, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

import kit
import meshes as finish
import surfaces
import wash

OUT = Path(sys.argv[1]); TEX = OUT/"tex"; TEX.mkdir(parents=True, exist_ok=True)
names = sys.argv[2].split(",")
arg = lambda i, d: type(d)(sys.argv[i]) if len(sys.argv) > i else d
samples, width, angle, reach, up, look = arg(3, 24), arg(4, 1600), arg(5, -58.), arg(6, 1.), arg(7, 14.), arg(8, .45)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
g = kit.build(names)


def surface(key):
    spec = g.materials[key]; f = TEX/f"T_{key}_{spec[0][1:]}.png"
    if not f.exists():
        (wash if key in kit.WASHED else surfaces).create(TEX, f.stem[2:], spec)
    m = bpy.data.materials.new(key); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = {"glass": .28, "metal": .64, "tarp": .58, "paint": .5}.get(spec[1], .92)
    t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(f)); l.new(t.outputs[0], b.inputs["Base Color"])
    q = TEX/(f.stem+"_N.png")
    if q.exists():
        t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(q)); t.image.colorspace_settings.name = "Non-Color"
        v = n.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = (1, -1, 1); v.inputs[2].default_value = (0, 1, 0)
        k = n.new("ShaderNodeNormalMap"); l.new(t.outputs[0], v.inputs[0]); l.new(v.outputs[0], k.inputs["Color"]); l.new(k.outputs[0], b.inputs["Normal"])
    return m


g.asset("Studio")
for i in range(-6, 6):
    for j in range(-6, 6): g.face("ground", [(i*20, j*20, 0), (i*20+20, j*20, 0), (i*20+20, j*20+20, 0), (i*20, j*20+20, 0)])
used = {s for p in g.parts.values() for s in p["slots"]}; mats = {k: surface(k) for k in sorted(used)}
lo, hi, tris = np.full(3, 1e9), np.full(3, -1e9), 0
for key, p in g.parts.items():
    me = bpy.data.meshes.new(key); me.from_pydata(p["verts"], [], p["faces"])
    for s in p["slots"]: me.materials.append(mats[s])
    me.polygons.foreach_set("material_index", np.array(p["ids"], dtype="i")); me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array(p["uv"], dtype="f").ravel())
    me.update(); finish.smooth(me)
    o = bpy.data.objects.new(key, me); sc.collection.objects.link(o)
    if key != "Studio":
        v = np.array(p["verts"]); lo, hi = np.minimum(lo, v.min(0)), np.maximum(hi, v.max(0)); me.calc_loop_triangles(); tris += len(me.loop_triangles)
print("SIZE", (hi-lo).round(2), "tris", tris, flush=True)
w = bpy.data.worlds.new("Haze"); sc.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links; bg = n["Background"]
bg.inputs[0].default_value = (.56, .78, 1, 1); bg.inputs[1].default_value = .91
hz = n.new("ShaderNodeBackground"); hz.inputs[0].default_value = (.66, .72, .69, 1); mx = n.new("ShaderNodeMixShader"); lp = n.new("ShaderNodeLightPath")
l.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); l.new(bg.outputs[0], mx.inputs[1]); l.new(hz.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["World Output"].inputs[0])
s = bpy.data.lights.new("Sun", "SUN"); s.energy = 4.9; s.angle = radians(3.2); s.color = (1, .97, .82); o = bpy.data.objects.new("Sun", s); sc.collection.objects.link(o)
o.rotation_euler = Vector((.62, .66, -1.1)).to_track_quat("-Z", "Y").to_euler()
size = float(np.linalg.norm(hi-lo)); a, e = radians(angle), radians(up); mid = (lo+hi)/2; mid[2] = lo[2]+(hi[2]-lo[2])*look
c = bpy.data.cameras.new("View"); c.lens = 40; o = bpy.data.objects.new("View", c); sc.collection.objects.link(o); sc.camera = o
from bpy_extras.object_utils import world_to_camera_view as seen
sc.render.resolution_x, sc.render.resolution_y = width, width*9//16
corners = [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (max(lo[2], 0), hi[2])]; r = size*3
for _ in range(9):
    o.location = Vector(mid)+Vector((cos(a)*cos(e), sin(a)*cos(e), sin(e)))*r; o.rotation_euler = (Vector(mid)-o.location).to_track_quat("-Z", "Y").to_euler(); bpy.context.view_layer.update()
    r *= max(max(abs(q.x-.5), abs(q.y-.5)) for q in (seen(sc, o, v) for v in corners))*2/.93*reach**.12
if os.environ.get("KALKBERG_VIEW"):  # Eye, target and lens for a look inside.
    v = [float(q) for q in os.environ["KALKBERG_VIEW"].split(",")]; o.location = v[:3]; o.rotation_euler = (Vector(v[3:6])-Vector(v[:3])).to_track_quat("-Z", "Y").to_euler(); c.lens = v[6]
sc.render.engine = "CYCLES"; sc.cycles.samples = samples; sc.cycles.max_bounces = 5; sc.cycles.use_denoising = True
sc.view_settings.look = "AgX - Medium High Contrast"; sc.render.resolution_x, sc.render.resolution_y = width, width*9//16
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
sc.render.filepath = str(OUT/(names[0]+(sys.argv[9] if len(sys.argv) > 9 else "")+".jpg")); bpy.ops.render.render(write_still=True)
