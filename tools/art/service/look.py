"""Preview one weapon with its baked maps. Development aid, nothing here ships.

    python tools/art/service/look.py tools/art/service/guns/harrier.py OUT_DIR [size] [views]

size 0 skips the bake. Views: L R left/right, Q rear quarter, F front quarter, T top, A aim.
A weapon module defines build(gun), and may define SIGHT and EYE for the aim view.
"""

import importlib.util
from math import radians
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build
import surface
from solid import Gun, park, spread

EYES = {"L": (0, 400, 30), "R": (0, -400, 30), "Q": (-260, 300, 170), "F": (300, -260, 120), "T": (-40, 60, 400)}


def world():
    sky = bpy.data.worlds.new("Studio")
    sky.use_nodes = True
    tree = sky.node_tree
    tree.nodes.clear()
    new = lambda kind: tree.nodes.new("ShaderNode" + kind)
    place, split, scale, ramp = new("TexCoord"), new("SeparateXYZ"), new("MapRange"), new("ValToRGB")
    lit, plain, ray, mix, out = new("Background"), new("Background"), new("LightPath"), new("MixShader"), new("OutputWorld")
    scale.inputs[1].default_value = -1
    stops = ramp.color_ramp.elements
    stops[0].color, stops[1].color = (.05, .05, .05, 1), (.75, .82, .95, 1)
    for at, colour in ((.46, (.10, .095, .09, 1)), (.5, (.55, .55, .55, 1)), (.62, (.30, .33, .38, 1))):
        stops.new(at).color = colour
    plain.inputs[0].default_value = (.36, .38, .41, 1)
    lit.inputs[1].default_value = .9
    for a, b in ((place.outputs["Generated"], split.inputs[0]), (split.outputs[2], scale.inputs[0]),
                 (scale.outputs[0], ramp.inputs[0]), (ramp.outputs[0], lit.inputs[0]),
                 (ray.outputs["Is Camera Ray"], mix.inputs[0]), (lit.outputs[0], mix.inputs[1]),
                 (plain.outputs[0], mix.inputs[2]), (mix.outputs[0], out.inputs[0])):
        tree.links.new(a, b)
    return sky


def shoot(path, target, eye, width, resolution=(1100, 680), samples=12, lens=None):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = resolution
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = .3
    scene.world = scene.world or world()
    for old in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]:
        bpy.data.objects.remove(old)
    aim = lambda v: v.to_track_quat('-Z', 'Y').to_euler()
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    bpy.context.collection.objects.link(camera)
    scene.camera = camera
    camera.location = eye
    camera.rotation_euler = aim(Vector(target) - Vector(eye))
    camera.data.clip_start, camera.data.clip_end = .3, 9000
    if lens:
        camera.data.angle = radians(lens)
    else:
        camera.data.type = 'ORTHO'
        camera.data.ortho_scale = width
    side, k = (1 if eye[1] > 0 else -1), width / 90
    for place, size, power in (((40, side * 160, 190), 120, 5.2e5), ((-150, side * 60, 70), 70, 2.6e5),
                               ((120, -side * 90, 120), 60, 3e5)):
        light = bpy.data.lights.new("Light", 'AREA')
        light.size, light.energy = size * k, power * k * k
        obj = bpy.data.objects.new("Light", light)
        bpy.context.collection.objects.link(obj)
        obj.location = Vector(target) + Vector(place) * k
        obj.rotation_euler = aim(-Vector(place))
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main(name, folder, size=1024, views="LQ", samples=2):
    start = time.time()
    source = Path(name).resolve()
    name = source.stem
    spec = importlib.util.spec_from_file_location("gun_" + name, source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    folder = Path(folder).resolve()
    build.clear()
    bpy.context.scene.world = None
    gun = Gun(name.capitalize())
    module.build(gun)
    obj = gun.assemble()
    loose = getattr(module, "LOOSE", {})
    spread(obj, loose)
    if size:
        surface.unwrap(obj)
        surface.dress(obj, surface.bake(obj, folder / "maps", size, samples))
    else:
        surface.flat(obj)
    park(obj, loose)
    points = [tuple(v.co) for v in obj.data.vertices]
    low, high = [min(a) for a in zip(*points)], [max(a) for a in zip(*points)]
    print(f"{gun.name}: {len(obj.data.polygons)} triangles, {[round(v, 1) for v in low + high]}", flush=True)
    middle = [(a + b) / 2 for a, b in zip(low, high)]
    width = max(high[0] - low[0], (high[2] - low[2]) * 1.7) * 1.12
    for view in views:
        path = folder / f"{gun.name}_{view}.png"
        if view == "A":
            z = getattr(module, "SIGHT", 12)
            shoot(path, (90, 0, z), (getattr(module, "EYE", -14), 0, z), 90, (900, 600), lens=50)
        else:
            shoot(path, middle, [a + b for a, b in zip(middle, EYES[view])], width)
    print(f"{gun.name}: done in {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main(args[0], args[1], int(args[2]) if len(args) > 2 else 1024, args[3] if len(args) > 3 else "LQ",
         int(args[4]) if len(args) > 4 else 2)
