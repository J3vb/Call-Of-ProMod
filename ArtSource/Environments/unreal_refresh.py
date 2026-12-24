"""Update the existing Crash and Wawa assets in place from the generated exports.

Run with -ExecutePythonScript in UE 5.9 after both studio.py scripts. A commandlet has
no static mesh subsystem. Package paths,
material slots, placements and the two levels stay untouched.
"""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir()))
ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
MESHES = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
TOOLS = ue.AssetToolsHelpers.get_asset_tools()
GRAPH = ue.MaterialEditingLibrary
ROUGH = ue.MaterialProperty.MP_ROUGHNESS


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


require(MESHES, "Start the full editor with -ExecutePythonScript, not -run=pythonscript")


def load(path, kind):
    asset = ASSETS.load_asset(path)
    require(isinstance(asset, kind), f"Missing {path}")
    return asset


def replace(source, package, factory, options=None):
    require(source.is_file(), f"Export {source.name} first")
    task = ue.AssetImportTask()
    task.filename = str(source)
    task.destination_path, task.destination_name = package.rsplit("/", 1)
    task.automated = True
    task.replace_existing = True
    task.replace_existing_settings = False
    task.save = False
    task.factory = factory
    task.options = options
    TOOLS.import_asset_tasks([task])
    found = [obj.get_path_name().split(".")[0] for obj in task.get_objects()]
    require(found == [package], f"Unexpected import result for {source.name}: {found}")
    return ASSETS.load_asset(package)


def texture(source, package):
    before = load(package, ue.Texture2D)
    keep = {name: before.get_editor_property(name) for name in ("compression_settings", "srgb")}
    after = replace(source, package, ue.TextureFactory())
    for name, value in keep.items():
        after.set_editor_property(name, value)
    return after


def material(root, key, props):
    """Return a changed material, or None. Roughness may pass through the detail layer."""
    mat = load(f"{root}/Surfaces/M_{key}", ue.Material)
    changed = False
    for name, value in (("two_sided", props["two_sided"]), ("used_with_nanite", not props["sky"])):
        if mat.get_editor_property(name) != value:
            mat.set_editor_property(name, value)
            changed = True
    rough = GRAPH.get_material_property_input_node(mat, ROUGH)
    if isinstance(rough, ue.MaterialExpressionConstant) and abs(rough.get_editor_property("r")-props["rough"]) > .001:
        rough.set_editor_property("r", props["rough"])
        changed = True
    if changed:
        GRAPH.recompile_material(mat)
    return mat if changed else None


def fbx_options(nanite):
    ui = ue.FbxImportUI()
    ui.automated_import_should_detect_type = False
    ui.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
    ui.import_mesh = True
    ui.import_materials = ui.import_textures = False
    data = ui.static_mesh_import_data
    data.combine_meshes = True
    data.auto_generate_collision = False
    data.convert_scene = False
    data.build_nanite = nanite
    data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    return ui


def mesh(root, name, spec, export):
    package = f"{root}/Meshes/SM_{name}"
    old = load(package, ue.StaticMesh)
    # Hulls come back from the FBX. Clear the old set so none are doubled.
    MESHES.remove_collisions(old)
    new = replace(export/f"SM_{name}.fbx", package, ue.FbxFactory(), fbx_options(name != "Sky"))
    slots = [str(slot.material_slot_name) for slot in new.get_editor_property("static_materials")]
    require(set(spec["slots"]) <= set(slots), f"{name} lost a slot: {slots}")
    for index, key in enumerate(slots):
        new.set_material(index, load(f"{root}/Surfaces/M_{key}", ue.Material))
    settings = new.get_editor_property("nanite_settings")
    settings.set_editor_property("enabled", name != "Sky")
    if name != "Sky":
        # Shots, footsteps and decals trace the fallback. Keep it identical.
        settings.set_editor_property("fallback_target", ue.NaniteFallbackTarget.RELATIVE_ERROR)
        settings.set_editor_property("fallback_relative_error", 0.0)
    MESHES.set_nanite_settings(new, settings, True)
    bounds = new.get_bounding_box()
    # Blender X is negated on import. See unreal_map.py.
    for expected, value in ((spec["hi"], (-bounds.min.x, bounds.max.y, bounds.max.z)),
                            (spec["lo"], (-bounds.max.x, bounds.min.y, bounds.min.z))):
        require(all(abs(a*100-b) < .35 for a, b in zip(expected, value)), f"{name} axis or scale {bounds}")
    boxes = new.get_editor_property("body_setup").get_editor_property("agg_geom").get_editor_property("box_elems")
    require(len(boxes) == len(spec["boxes"]), f"{name} has {len(boxes)} hulls, expected {len(spec['boxes'])}")
    if spec["group"] == "Loose":
        MESHES.add_simple_collisions(new, ue.ScriptCollisionShapeType.NDOP10_Z)
    return new


def refresh(level):
    root = f"/Game/ProMod/Maps/{level}"
    export = SAVED/level/"Export"
    plan = json.loads((export/"layout.json").read_text(encoding="utf-8"))
    names = {path.rsplit(".", 1)[-1].removeprefix("SM_")
             for path in ASSETS.list_assets(f"{root}/Meshes", False, False)}
    require(names == set(plan["assets"]), f"{level} mesh list changed: {names ^ set(plan['assets'])}")
    pending = []
    for key, props in plan["materials"].items():
        for suffix in ("", "_N") if props["bump"] else ("",):
            pending.append(texture(export/f"T_{key}{suffix}.png", f"{root}/Textures/T_{key}{suffix}"))
        pending.append(material(root, key, props))
    pending += [mesh(root, name, spec, export) for name, spec in plan["assets"].items()]
    # Validate every asset before the first save, so a failure leaves the disk as it was.
    return [asset for asset in pending if asset]


ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.Enable 0")
result = {level: refresh(level) for level in ("Crash", "Wawa")}
for level, changed in result.items():
    for asset in changed:
        require(ASSETS.save_loaded_asset(asset, False), f"Save failed {asset.get_name()}")
    ue.log(f"{level.upper()} REFRESHED {len(changed)} packages")
