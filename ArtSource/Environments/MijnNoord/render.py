"""Pictures of the set. Run: python render.py -- OUT SAMPLES WIDTH VIEW[,VIEW]. Needs bpy 5.3."""
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Vector

import build
import scene

args = sys.argv[sys.argv.index("--")+1:]
OUT, samples, width, views = Path(args[0]), int(args[1]), int(args[2]), args[3].split(",")
for name in views:
    view = build.VIEWS[name]
    g = build.kit()
    g.layout.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    view["place"](g)
    scene.assemble(sc, g, OUT/"tex")
    scene.light(sc, view.get("mood", "day"), view.get("lamps", ()))
    for i, (pos, aim, lens) in enumerate(view["cams"]):
        cam = bpy.data.cameras.new(name)
        cam.lens, cam.clip_end = lens, 900
        ob = bpy.data.objects.new(name, cam)
        sc.collection.objects.link(ob)
        ob.location = pos
        ob.rotation_euler = (Vector(aim)-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        sc.camera = ob
        sc.cycles.samples = samples
        sc.render.resolution_x, sc.render.resolution_y = width, round(width*view.get("ratio", .5625))
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 92
        sc.render.filepath = str(OUT/(name+(f"-{i+1}" if len(view["cams"]) > 1 else "")+".jpg"))
        bpy.ops.render.render(write_still=True)
        print("VIEW", sc.render.filepath, flush=True)
