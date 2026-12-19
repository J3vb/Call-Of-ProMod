"""Blender background entry point. Never save a scene or user preferences."""

import json
from math import degrees, radians
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector


def matches(obj, pos, rotation):
    expected = Matrix.LocRotScale(Vector(pos), Euler(rotation), Vector((1, 1, 1)))
    return all((actual-target).length < .0001 for actual, target in zip(obj.matrix_world, expected))


def check_scene(scene, data, deps):
    """Match every placement including duplicates, camera lens and material slots."""
    if scene.unit_settings.scale_length != 1 or scene.render.pixel_aspect_x != scene.render.pixel_aspect_y:
        raise ValueError("Expected metre units and square pixels")
    remaining = [obj.evaluated_get(deps) for obj in scene.objects if obj.type == "MESH"]
    for key, pos, yaw in data["layout"]:
        for obj in remaining:
            if obj.data.name == "SM_"+key and matches(obj, pos, (0, 0, radians(yaw))):
                break
        else:
            raise ValueError(f"Unmatched placement {key} {pos} {yaw}")
        remaining.remove(obj)
        if [slot.name for slot in obj.material_slots] != data["assets"][key]["slots"]:
            raise ValueError(f"Check slots on {key}")
    if remaining:
        raise ValueError(f"Unexpected objects {remaining}")
    for key, pos, yaw, pitch, fov in data["cameras"]:
        cam = scene.objects[key].evaluated_get(deps)
        if (not matches(cam, pos, (radians(90+pitch), 0, radians(yaw-90)))
                or cam.data.type != "PERSP" or cam.data.sensor_fit == "VERTICAL"
                or cam.parent or cam.constraints or cam.data.shift_x or cam.data.shift_y
                or abs(degrees(cam.data.angle)-fov) > .001):
            raise ValueError(f"Check camera {key}")
    for image in bpy.data.images:
        if image.source == "FILE" and not image.packed_file:
            raise ValueError(f"Unpacked texture {image.name}")


def render():
    source, folder, backend = sys.argv[sys.argv.index("--")+1:]
    out = Path(folder)
    data = json.loads((out / "survey.json").read_text(encoding="utf-8"))
    bpy.ops.wm.open_mainfile(filepath=source, load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    # Render the 3D view only, without invoking any saved file-output nodes.
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    deps = bpy.context.evaluated_depsgraph_get()
    check_scene(scene, data, deps)
    hits = []
    for ray in data["rays"]:
        a = Vector(ray["start"])
        delta = Vector(ray["end"]) - a
        hit, p, _, _, obj, _ = scene.ray_cast(deps, a, delta.normalized(), distance=delta.length)
        hits.append(dict(asset=obj.data.name[3:], distance=(p-a).length) if hit else None)

    scene.render.engine = "CYCLES"
    if backend == "OPTIX":
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == backend
        if not any(d.use for d in prefs.devices):
            raise RuntimeError("No OptiX device. Run without --optix for CPU rendering.")
        scene.cycles.device = "GPU"
    else:
        scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.use_persistent_data = True
    scene.render.use_border = False
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.use_stamp = False

    def capture(cam, filename, pixels):
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y = pixels
        scene.render.filepath = str(out / filename)
        if bpy.ops.render.render(write_still=True) != {"FINISHED"}:
            raise RuntimeError(filename)

    plan = data["plan"]
    cam = bpy.data.objects.new("Survey", bpy.data.cameras.new("Survey"))
    scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = plan["pixels"][0] / plan["ppm"]
    cam.data.clip_end = 450
    cam.location = (*plan["center"], 90)
    capture(cam, "overhead.png", plan["pixels"])
    for key, *_ in data["cameras"]:
        capture(scene.objects[key], key+".png", data["view_pixels"])
    evidence = dict(blender=bpy.app.version_string, backend=backend, hits=hits)
    (out / "render.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")


if __name__ == "__main__":
    render()
