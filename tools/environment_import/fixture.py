"""Generate a small local import test with Blender 5.3 in factory-startup background mode."""

import json
from pathlib import Path

import bpy


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "CallOfProMod/Saved/EnvironmentImport/FixtureInput/ArtSource/Environments/Shared/Export"
RIGHTS = {
    "author": "Call Of ProMod environment team",
    "origin": "Team original procedural geometry and textures from tools/environment_import/fixture.py",
    "license": "Internal project testing only",
    "redistribution": "local-only",
    "modifications": "Generated directly from primitives and constant pixel values",
    "attribution": "Call Of ProMod environment team",
}


def texture(name, rgb):
    image = bpy.data.images.new(name, width=16, height=16, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    image.pixels[:] = (*rgb, 1.0) * (16 * 16)
    image.filepath_raw = str(OUT / (name + ".png"))
    image.file_format = "PNG"
    image.save()
    return name + ".png"


def material(key, color, roughness, metallic, normal):
    mat = bpy.data.materials.new("M_EK_Test" + key)
    mat.diffuse_color = (*color, 1.0)
    prefix = "T_EK_Test" + key
    srgb = tuple(1.055 * channel ** (1 / 2.4) - 0.055 for channel in color)
    return dict(name=mat.name, base_color=color, roughness=roughness, metallic=metallic,
                base_color_file=texture(prefix + "_BC", srgb),
                normal_file=texture(prefix + "_N", normal),
                orm_file=texture(prefix + "_ORM", (1.0, roughness, metallic)), provenance=RIGHTS)


def box(name, center, size):
    # Apply the centimetre coordinates to vertices so every origin is the module's bottom centre.
    bpy.ops.mesh.primitive_cube_add(size=1, calc_uvs=True, location=[v / 100 for v in center])
    obj = bpy.context.object
    obj.name = name
    obj.scale = [v / 100 for v in size]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def export(key, size, parts, collision, materials):
    name = "SM_EK_Test" + key
    slots = [mat["name"] for mat in materials]
    objects = []
    for center, extent, slot in parts:
        part = box(name if not objects else "Detail", center, extent)
        part.data.materials.append(bpy.data.materials[slots[slot]])
        objects.append(part)
    for part in objects:
        part.select_set(True)
    obj = objects[0]
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.join()
    bevel = obj.modifiers.new("Edge", "BEVEL")
    bevel.width = 0.008
    bevel.segments = 2
    hulls = [box(f"UBX_{name}_{i:02}", center, extent) for i, (center, extent) in enumerate(collision)]
    for item in [obj, *hulls]:
        item.select_set(True)
    bpy.context.view_layer.objects.active = obj
    result = bpy.ops.export_scene.fbx(
        filepath=str(OUT / (name + ".fbx")), use_selection=True, object_types={"MESH"},
        axis_forward="-Y", axis_up="Z", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE",
        mesh_smooth_type="FACE", bake_anim=False, path_mode="STRIP")
    if "FINISHED" not in result:
        raise RuntimeError(f"FBX export failed for {name}")
    return dict(name=name, file=name + ".fbx", size_cm=size, nominal_size_cm=size, pivot="bottom_center",
                collision="box" if len(hulls) == 1 else "boxes",
                collision_boxes=[dict(center_cm=c, size_cm=s) for c, s in collision],
                materials=slots, provenance=RIGHTS)


def main():
    if not bpy.app.background or OUT.resolve() != OUT:
        raise RuntimeError("Run in background with an unlinked fixture directory")
    OUT.mkdir(parents=True, exist_ok=False)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    materials = [
        material("Steel", (0.08, 0.15, 0.20), 0.45, 0.65, (0.5, 0.5, 1.0)),
        material("Amber", (0.95, 0.35, 0.02), 0.64, 0.05, (0.52, 0.5, 1.0)),
    ]
    vent = [((0, 0, 50), (120, 52, 100), 0)]
    vent += [((0, y, z), (96, 4, 6), 1) for y in (-28, 28) for z in range(20, 81, 12)]
    jib = [((-50, 0, 10), (60, 60, 20), 0),
           ((-50, 0, 90), (30, 30, 140), 0),
           ((0, 0, 170), (160, 40, 20), 1)]
    meshes = [
        export("Vent", (120, 60, 100), vent, [((0, 0, 50), (120, 60, 100))], materials),
        export("Jib", (160, 60, 180), jib, [(c, s) for c, s, _ in jib], materials),
    ]
    manifest = dict(version=1, units="cm", grid_cm=10, materials=materials, meshes=meshes)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
