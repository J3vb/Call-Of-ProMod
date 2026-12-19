"""Run only via the disposable Kit project commandlet. No map saves or batch replacement."""

import json
import math
import os
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.environment_import.plan import (
    EXPORT, MAPS, ROOT, TARGET, check_measurements, close, digest, plan, require, workspace,
)

TAG = "EnvironmentKitV1"
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
EDITOR = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
ACTORS = ue.get_editor_subsystem(ue.EditorActorSubsystem)
GRAPH = ue.MaterialEditingLibrary
COMP = ue.TextureCompressionSettings
SAMPLE = ue.MaterialSamplerType
PROP = ue.MaterialProperty
CHANNELS = {
    MAPS[0]: (COMP.TC_DEFAULT, SAMPLE.SAMPLERTYPE_COLOR, [("RGB", PROP.MP_BASE_COLOR)]),
    MAPS[1]: (COMP.TC_NORMALMAP, SAMPLE.SAMPLERTYPE_NORMAL, [("RGB", PROP.MP_NORMAL)]),
    MAPS[2]: (COMP.TC_MASKS, SAMPLE.SAMPLERTYPE_MASKS, [
        ("R", PROP.MP_AMBIENT_OCCLUSION), ("G", PROP.MP_ROUGHNESS), ("B", PROP.MP_METALLIC)]),
}


def import_file(path, mesh):
    task = ue.AssetImportTask()
    task.filename = str(path)
    task.destination_path = TARGET
    task.automated = True
    task.replace_existing = False
    task.save = False
    if mesh:
        task.factory = ue.FbxFactory()
        ui = ue.FbxImportUI()
        ui.automated_import_should_detect_type = False
        ui.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
        ui.import_as_skeletal = ui.import_materials = ui.import_textures = False
        ui.import_mesh = True
        settings = ui.static_mesh_import_data
        settings.combine_meshes = False
        settings.auto_generate_collision = False
        settings.convert_scene = False
        settings.convert_scene_unit = True
        settings.import_uniform_scale = 1.0
        task.options = ui
    else:
        task.factory = ue.TextureFactory()
    TOOLS.import_asset_tasks([task])
    objects = task.get_objects()
    require(len(objects) == 1, f"{path.name}: expected one imported object, got {objects}")
    return objects[0]


def surface(material, spec, assets, new):
    for i, (key, (_, sampler, links)) in enumerate(CHANNELS.items()):
        texture = assets[Path(spec[key]).stem]
        if new:
            node = GRAPH.create_material_expression(material, ue.MaterialExpressionTextureSample, -480, i * 320)
            node.set_editor_property("texture", texture)
            node.set_editor_property("sampler_type", sampler)
            for pin, prop in links:
                require(GRAPH.connect_material_property(node, pin, prop), f"{spec['name']}: {key} connection")
        for pin, prop in links:
            source = GRAPH.get_material_property_input_node(material, prop)
            require(source and source.get_editor_property("texture") == texture
                    and source.get_editor_property("sampler_type") == sampler
                    and GRAPH.get_material_property_input_node_output_name(material, prop) == pin,
                    f"{spec['name']}: expected {key} {pin}")
    if new and os.environ["KIT_RENDER"] == "1":
        GRAPH.recompile_material(material)


def xyz(v):
    return [v.x, v.y, v.z]


def collision(mesh, spec):
    body = mesh.get_editor_property("body_setup")
    geometry = body.get_editor_property("agg_geom")
    boxes = geometry.get_editor_property("box_elems")
    remaining = list(spec["collision_boxes"])
    covered = {h: False for h in (48, 104, 164)}
    other = ("sphere_elems", "sphyl_elems", "convex_elems", "tapered_capsule_elems")
    require(len(boxes) == len(remaining) and not any(geometry.get_editor_property(k) for k in other),
            f"{spec['name']}: unexpected collision")
    for box in boxes:
        get = box.get_editor_property
        center = xyz(get("center"))
        center[0] *= -1  # FBX -Y/Z with scene conversion off mirrors X.
        rotation = get("rotation")
        require(all(abs(angle - 90 * round(angle / 90)) < 0.01
                    for angle in (rotation.pitch, rotation.yaw, rotation.roll)), "rotated UBX")
        # A quarter turn swaps the two extents perpendicular to that axis.
        size = [get("x"), get("y"), get("z")]
        for angle, i, j in ((rotation.roll, 1, 2), (rotation.pitch, 0, 2), (rotation.yaw, 0, 1)):
            if round(angle / 90) % 2:
                size[i], size[j] = size[j], size[i]
        match = next((b for b in remaining if close(center, b["center_cm"]) and close(size, b["size_cm"])), None)
        require(match, f"{spec['name']}: unmatched collision box {center} {size}")
        remaining.remove(match)
        for height in covered:
            if abs(center[0]) <= size[0] / 2 and abs(center[2] - height) <= size[2] / 2:
                covered[height] = True
    return dict(boxes=len(boxes), blocked_at_center_cm=[h for h in covered if covered[h]])


def geometry_digest(mesh):
    """Detect renamed or re-exported geometry independently of FBX metadata and vertex order."""
    data = mesh.get_static_mesh_description(0)
    triangles = []
    for index in range(data.get_triangle_count()):
        key = ue.TriangleID()
        key.import_text(f"(IDValue={index})")
        require(data.is_triangle_valid(key), "expected dense LOD0 triangle indices")
        # Fetch exactly three corners. UE 5.9's bulk GetTriangleVertices can return extra IDs.
        points = []
        for corner in range(3):
            instance = data.get_triangle_vertex_instance(key, corner)
            vertex = data.get_vertex_instance_vertex(instance)
            require(data.is_vertex_valid(vertex), "invalid LOD0 vertex")
            points.append(xyz(data.get_vertex_position(vertex)))
        triangles.append(sorted(tuple(round(c * 100) for c in point) for point in points))
    require(triangles, "empty LOD0")
    return digest(sorted(triangles))


def inspect_mesh(mesh, spec, assets, new):
    name = spec["name"]
    slots = [str(m.material_slot_name) for m in mesh.get_editor_property("static_materials")]
    require(sorted(slots) == sorted(spec["materials"]), f"{name}: unexpected slots {slots}")
    for i, key in enumerate(slots):
        if new:
            mesh.set_material(i, assets[key])
        require(mesh.get_material(i) == assets[key], f"{name}: material mismatch {key}")
    bounds = mesh.get_bounding_box()
    triangles = mesh.get_num_triangles(0)
    require(triangles > 0 and mesh.get_num_tex_coords(0) > 0, f"{name}: geometry or UVs missing")
    return dict(triangles=triangles, slots=slots, geometry_sha256=geometry_digest(mesh),
                minimum=xyz(bounds.min), maximum=xyz(bounds.max), **collision(mesh, spec))


def load_kit(reviewed, root):
    assets, results, metrics = {}, {}, {}
    batches = [(ue.Texture2D, reviewed["textures"]), (ue.Material, reviewed["materials"]),
               (ue.StaticMesh, reviewed["meshes"])]
    for kind, entries in batches:
        for spec in entries:
            name = spec["name"]
            path = f"{TARGET}/{name}"
            if EDITOR.does_asset_exist(path):
                old = EDITOR.load_asset(path)
                require(isinstance(old, kind) and EDITOR.get_metadata_tag(old, TAG) == digest(spec),
                        f"refusing to replace {path}")
                assets[name] = old

    for kind, entries in batches:
        for spec in entries:
            name = spec["name"]
            new = name not in assets
            if new:
                if kind == ue.Material:
                    assets[name] = TOOLS.create_asset(name, TARGET, kind, ue.MaterialFactoryNew())
                else:
                    assets[name] = import_file(root / EXPORT / spec["file"], kind == ue.StaticMesh)
            obj = assets[name]
            require(isinstance(obj, kind) and obj.get_path_name() == f"{TARGET}/{name}.{name}",
                    f"wrong import type or path: {obj}")
            if kind == ue.Texture2D:
                compression = CHANNELS[spec["channel"]][0]
                srgb = spec["channel"] == MAPS[0]
                if new:
                    obj.set_editor_property("compression_settings", compression)
                    obj.set_editor_property("srgb", srgb)
                    obj.set_editor_property("flip_green_channel", False)
                require(obj.get_editor_property("compression_settings") == compression
                        and obj.get_editor_property("srgb") == srgb
                        and not obj.get_editor_property("flip_green_channel"), f"{name}: invalid map settings")
            elif kind == ue.Material:
                surface(obj, spec, assets, new)
            else:
                metrics[name] = inspect_mesh(obj, spec, assets, new)
            if new:
                EDITOR.set_metadata_tag(obj, TAG, digest(spec))
            results[name] = "created" if new else "verified"
    check_measurements(reviewed["meshes"], metrics)
    return assets, results, metrics


def place(specs, assets):
    # The two temporary arrays use distinct transforms and the same UObject references.
    pitch = math.ceil(max(max(s["size_cm"]) for s in specs) / 20) * 20 + 60
    width = (len(specs) - 1) * pitch
    instances = {}
    for i, spec in enumerate(specs):
        name = spec["name"]
        x = i * pitch - width // 2
        for offset, yaw in ((-pitch, 0), (pitch, 180)):
            pos = ue.Vector(x if yaw == 0 else -x, offset, 0)
            actor = ACTORS.spawn_actor_from_class(ue.StaticMeshActor, pos, ue.Rotator(0, 0, yaw), True)
            actor.static_mesh_component.set_static_mesh(assets[name])
            actor.static_mesh_component.set_collision_profile_name("BlockAll")
            require(actor.static_mesh_component.static_mesh == assets[name]
                    and abs(actor.get_actor_rotation().yaw - yaw) % 360 < 0.01
                    and close(xyz(actor.get_actor_location()), xyz(pos)), f"{name}: instance failed")
            instances[name] = instances.get(name, 0) + 1
    return instances, width + pitch, pitch


def capture(run, width, pitch):
    span = max(width * 0.9, pitch * 4)
    center = ue.Vector(0, 0, pitch / 4)
    pos = ue.Vector(span * 0.12, -span, span * 0.7)
    # A transient engine plane gives the dark metalwork contrast and catches shadows.
    floor = ACTORS.spawn_actor_from_class(ue.StaticMeshActor, ue.Vector(0, 0, -0.5), ue.Rotator(), True)
    floor.static_mesh_component.set_static_mesh(ue.load_asset("/Engine/BasicShapes/Plane"))
    floor.static_mesh_component.set_material(0, ue.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    floor.set_actor_scale3d(ue.Vector(span / 10, span / 10, 1))
    for angle, intensity in ((120, 3.2), (15, 1.4), (-80, 0.8)):
        actor = ACTORS.spawn_actor_from_class(ue.DirectionalLight, center, ue.Rotator(0, -42, angle), True)
        light = actor.get_component_by_class(ue.DirectionalLightComponent)
        light.set_mobility(ue.ComponentMobility.MOVABLE)
        light.set_intensity(intensity)
        light.set_cast_shadows(angle == 120)
    cam = ACTORS.spawn_actor_from_class(ue.SceneCapture2D, pos, ue.MathLibrary.find_look_at_rotation(pos, center), True)
    target = ue.RenderingLibrary.create_render_target2d(cam, 1920, 1080, ue.TextureRenderTargetFormat.RTF_RGBA8)
    comp = cam.capture_component2d
    comp.set_editor_property("capture_every_frame", False)
    comp.set_editor_property("capture_on_movement", False)
    comp.set_editor_property("capture_source", ue.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    comp.set_editor_property("projection_type", ue.CameraProjectionMode.ORTHOGRAPHIC)
    comp.set_editor_property("ortho_width", max(width * 1.07, pitch * 3.65))
    comp.set_editor_property("fov_angle", 60.0)
    comp.set_editor_property("texture_target", target)
    ue.SystemLibrary.execute_console_command(cam, "Editor.AsyncAssetCompilationFinishAll")
    comp.capture_scene()
    ue.RenderingLibrary.export_render_target(cam, target, str(run), "preview.png")


def main():
    folder = workspace(os.environ["KIT_SLOT"])
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.get_project_file_path()))
    require(project.resolve() == folder / "Kit.uproject" and ue.SystemLibrary.get_engine_version().startswith("5.9."),
            "wrong project or engine")
    root = workspace(os.environ["KIT_INPUT"]) if os.environ["KIT_INPUT"] else ROOT
    reviewed = plan(root)
    require(reviewed["plan_sha256"] == os.environ["KIT_PLAN"], "changed export")
    run = folder / os.environ["KIT_RUN"]
    assets, results, metrics = load_kit(reviewed, root)
    instances, width, pitch = place(reviewed["meshes"], assets)
    if os.environ["KIT_RENDER"] == "1":
        capture(run, width, pitch)
    require(plan(root) == reviewed, "export changed during import")
    for name, result in results.items():
        if result == "created":
            require(EDITOR.save_loaded_asset(assets[name], False), f"save failed: {name}")
    with (run / "receipt.json").open("x", encoding="utf-8") as file:
        json.dump(dict(plan_sha256=reviewed["plan_sha256"], results=results,
                       meshes=metrics, instances=instances), file, indent=2)


if __name__ == "__main__":
    main()
