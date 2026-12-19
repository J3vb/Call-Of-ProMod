"""Foundry Asset Browser catalogue, linked demonstration scenes and Cycles previews."""
from math import radians
from pathlib import Path
import sys
import tempfile
import uuid

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build
from build import AUTHOR, EXPORT, SHARED

LIBRARY = SHARED / "Library"
PREVIEWS = SHARED / "Previews"
DRAFT = "draft" in sys.argv
GROUPS = ("Bays", "Street", "Fixtures", "Finishes")
CATALOGS = {k: str(uuid.uuid5(uuid.NAMESPACE_URL, "CallOfProMod/Foundry/" + k)) for k in GROUPS}


def shader(mat, record):
    tree = mat.node_tree
    bs = tree.nodes.get("Principled BSDF")
    link = tree.links.new

    def node(kind, x, y):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = x, y
        return n

    def tex(field, y):
        filename = record[field]
        n = node("TexImage", -1320, y)
        image = n.image = bpy.data.images.load(str(EXPORT / filename))
        if field != "base_color_file":
            image.colorspace_settings.name = "Non-Color"
        image.pack()
        image.filepath = image.packed_files[0].filepath = "//../Export/" + filename
        return n.outputs["Color"]

    link(tex("base_color_file", 490), bs.inputs["Base Color"])
    separate = node("SeparateColor", -840, 80)
    separate.label = "Occlusion / roughness / metallic"
    link(tex("orm_file", 80), separate.inputs["Color"])
    link(separate.outputs[1], bs.inputs["Roughness"])
    link(separate.outputs[2], bs.inputs["Metallic"])
    flip = node("VectorMath", -840, -340)
    flip.operation = "MULTIPLY_ADD"
    flip.label = "DirectX to OpenGL"
    flip.inputs[1].default_value = (1, -1, 1)
    flip.inputs[2].default_value = (0, 1, 0)
    normal = node("NormalMap", -520, -340)
    link(tex("normal_file", -340), flip.inputs[0])
    link(flip.outputs[0], normal.inputs["Color"])
    link(normal.outputs[0], bs.inputs["Normal"])


def mark(item, group, description):
    item.asset_mark()
    item.asset_data.author = AUTHOR
    item.asset_data.description = description
    item.asset_data.catalog_id = CATALOGS[group]
    for tag in ("Foundry", group, "Modular"):
        item.asset_data.tags.new(tag)


def add(scene, name, data, pos):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = pos
    return obj


def studio(scene, name, position, target, span, sun, energy=4.2):
    scene.name = name
    scene.unit_settings.system = "METRIC"
    scene.world = bpy.data.worlds.new(name)
    background = scene.world.node_tree.nodes["Background"]
    background.inputs["Color"].default_value = (.77, .87, 1, 1)
    background.inputs["Strength"].default_value = .86
    key = add(scene, "Daylight", bpy.data.lights.new("Daylight", "SUN"), (0, 0, 10))
    key.rotation_euler = (-Vector(sun)).to_track_quat("-Z", "Y").to_euler()
    key.data.energy = energy
    key.data.angle = radians(8)
    key.data.color = (1, .84, .64)
    camera = add(scene, name + " Camera", bpy.data.cameras.new(name), position)
    camera.rotation_euler = (Vector(target)-Vector(position)).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = span
    scene.camera = camera
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.max_bounces = 4
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.filepath = "//Previews/" + name + ".png"


def render(scene, path, width, height, samples=24):
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 45 if DRAFT and width > 256 else 100
    scene.cycles.samples = 3 if DRAFT else samples
    scene.render.filepath = str(path)
    bpy.ops.render.render(scene=scene.name, write_still=True)
    scene.render.filepath = "//Previews/" + scene.name + ".png"


def portrait(scene, item, subject):
    scene.camera.data.ortho_scale = max(subject.dimensions.x, subject.dimensions.z) * 1.21
    with tempfile.TemporaryDirectory(dir=PREVIEWS) as temp:
        path = Path(temp) / "Thumb.png"
        render(scene, path, 256, 256, 6)
        img = bpy.data.images.load(str(path))
        preview = item.preview_ensure()
        preview.is_image_custom = True
        preview.image_size = img.size
        preview.image_pixels_float[:] = img.pixels[:]
        bpy.data.images.remove(img)


def configure_view():
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    # The factory Shading workspace stores the OS documents path.
                    # Overwrite the entire old string before shortening the buffer.
                    space.params.directory = b"/" * len(space.params.directory)
                    space.params.directory = b"//"
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"


def save(path):
    configure_view()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.file_preview_type = "NONE"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)


def label(scene, text, size, x, z, ink):
    font = bpy.data.curves.new("Label", "FONT")
    font.body = text
    font.size = size
    font.materials.append(ink)
    obj = add(scene, text, font, (x, -2.7, z))
    obj.rotation_euler.x = radians(90)
    obj.visible_shadow = False


def library(objects, materials, data):
    scene = bpy.context.scene
    studio(scene, "Catalogue", (0, -22, 0), (0, 0, 0), 16, (-4, -7, 9))
    scene.render.film_transparent = True
    for obj in objects.values():
        scene.collection.objects.unlink(obj)
    for record, obj in zip(data["meshes"], objects.values(), strict=True):
        mark(obj, record["category"], record["use"] + " | 10 cm grid | bottom centre")
        obj["nominal_cm"] = record["nominal_size_cm"]
        obj["collision_boxes"] = len(record["collision_boxes"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.72, segments=48, ring_count=32)
    ball = bpy.context.object
    bpy.ops.object.shade_smooth()
    for record, mat in zip(data["materials"], materials.values(), strict=True):
        shader(mat, record)
        mark(mat, "Finishes", f"Tile over {record['tile_cm']} cm | 512 texels/metre")
        ball.data.materials.clear()
        ball.data.materials.append(mat)
        portrait(scene, mat, ball)
    bpy.data.meshes.remove(ball.data, do_unlink=True)

    exhibits = []
    for key, obj in objects.items():
        sample = add(scene, key, obj.data, (0, 0, 0))
        sample.rotation_mode = "ZXY"
        sample.rotation_euler = (radians(24 if key not in ("Walk", "Roof") else 40),
                                 0, radians(-27 if key != "Service" else -16))
        bpy.context.view_layer.update()
        points = [sample.matrix_world @ v.co for v in sample.data.vertices]
        sample.location = [-(min(axis)+max(axis))/2 for axis in zip(*points)]
        bpy.context.view_layer.update()
        portrait(scene, obj, sample)
        sample.hide_render = True
        exhibits.append(sample)

    scene.render.film_transparent = False
    scene.camera.data.ortho_scale = 16
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.79, .84, .81, 1)
    ink = bpy.data.materials.new("Catalogue Ink")
    ink.diffuse_color = (.012, .043, .048, 1)
    ink.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = ink.diffuse_color
    label(scene, "FOUNDRY    /    01", .59, -7.45, 6.72, ink)
    label(scene, "MODULAR STREET KIT     +     10 CM GRID", .25, 2.45, 6.8, ink)
    for i, (sample, record) in enumerate(zip(exhibits, data["meshes"])):
        x, z = (i % 3-1)*5.1, 4.25 - (i//3)*4.52
        sample.hide_render = False
        sample.scale *= 3.49 / max(sample.dimensions.x, sample.dimensions.z)
        sample.location *= sample.scale.x
        sample.location += Vector((x, 0, z))
        label(scene, f"{i+1:02}   {sample.data.name[6:].upper()}", .29, x-2.15, z-2.13, ink)
        label(scene, " x ".join(map(str, record["nominal_size_cm"])), .236, x+.04, z-2.12, ink)
    render(scene, PREVIEWS / "Catalogue.png", 1440, 1350)
    save(LIBRARY / "Foundry.blend")
    cats = [f"{id_}:Foundry/{group}:Foundry-{group}" for group, id_ in CATALOGS.items()]
    (LIBRARY / "blender_assets.cats.txt").write_text("VERSION 1\n\n" + "\n".join(cats) + "\n", encoding="utf-8")


def examples():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(LIBRARY / "Foundry.blend"), link=True) as (source, target):
        target.meshes = [key for key in source.meshes if key.startswith("SM_EK_")]
    meshes = {mesh.name[6:]: mesh for mesh in target.meshes}
    meshes["Door"].library.filepath = "//Library/Foundry.blend"

    def place(key, x, y, z=0, angle=0):
        obj = add(scene, key, meshes[key], (x, y, z))
        obj.rotation_euler.z = radians(angle)

    def stage(color):
        bpy.context.window.scene = scene
        bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.2))
        floor = bpy.context.object
        floor.name = "Display surface"
        mat = bpy.data.materials.new("Cyclorama")
        mat.diffuse_color = (*color, 1)
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = mat.diffuse_color
        floor.data.materials.append(mat)

    def plinth(x, y, w, d, z=0):
        # Non-exported display base below the wall datum. Reuse the cast finish.
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z-.1))
        slab = bpy.context.object
        slab.name = "Display base"
        slab.scale = (w, d, .2)
        slab.data.materials.append(bpy.data.materials["M_EK_Stone"])

    scene = bpy.context.scene
    studio(scene, "Kiosk", (7.5, -14, 8), (0, .9, 1.48), 12.5, (-5, -6, 8))
    stage((.55, .50, .42))
    plinth(0, 1.4, 5.6, 3.2)
    # A shallow, two-bay kiosk with a projecting roof and a side utility panel.
    for x in (-2.6, 2.6):
        for y in (0, 2.8):
            place("Corner", x, y)
        place("Wall", x, 1.4, angle=90)
    for x in (-1.2, 1.2):
        place("Wall", x, 2.8)
        place("Walk", x, -.8, -.2)
    for x in (-2.4, 0, 2.4):
        for y in (.2, 2.6):
            place("Roof", x, y, 3.2)
    place("Door", -1.2, 0)
    place("Window", 1.2, 0)
    place("Canopy", 1.2, -.65, 2.3)
    place("Service", 2.9, 1.3, .3, 90)
    place("Fence", -4, 0, -.2)
    place("Fence", 4, 2.8, -.2)
    render(scene, PREVIEWS / "Kiosk.png", 1600, 1040)

    scene = bpy.data.scenes.new("Loading")
    studio(scene, "Loading", (-9, -15, 9.2), (-.25, .6, 3.16), 15.2, (5, -8, 6), 5.4)
    stage((.27, .33, .38))
    plinth(-2.4, 1.4, 3.2, 3.2)
    plinth(-2.4, 1.4, 2.54, 2.54, 3.2)
    plinth(1.8, 2.8, 5.2, .4)
    # A double-height watch booth overlooks a recessed fenced loading apron.
    for z in (0, 3.2):
        for x in (-3.8, -1):
            for y in (0, 2.8):
                place("Corner", x, y, z)
            place("Window" if z else "Wall", x, 1.4, z, 90)
        place("Window" if z else "Door", -2.4, 0, z)
        place("Wall", -2.4, 2.8, z)
    for x in (-3.6, -1.2):
        for y in (.2, 2.6):
            place("Roof", x, y, 6.4)
    for x in (.4, 2.8):
        place("Wall", x, 2.8)
        place("Canopy", x, 2.15, 2.3)
        for y in (-.4, .8, 2):
            place("Walk", x, y, -.2)
    place("Corner", 4.2, 2.8)
    place("Fence", 4.2, 1.4, -.2, 90)
    place("Fence", 4.2, -1, -.2, 90)
    place("Service", -4.1, 1.4, .3, -90)
    for x in (-2, -4.4):
        place("Walk", x, -.8, -.2)
    place("Fence", -4.4, -1.4)
    render(scene, PREVIEWS / "Loading.png", 1600, 1040)
    bpy.context.window.scene = bpy.data.scenes["Kiosk"]
    save(SHARED / "Examples.blend")


if __name__ == "__main__":
    LIBRARY.mkdir(parents=True, exist_ok=True)
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    library(*build.build())
    examples()
