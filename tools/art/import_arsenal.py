"""UE 5.9 Python commandlet. Add only the four Field extensions, never replace assets."""

import hashlib
import os
from pathlib import Path

import unreal as ue

PROJECT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
SOURCE = PROJECT.parent / "ArtSource/Weapons"
TARGET = "/Game/ProMod/Weapons/Field"
PACKAGES = PROJECT / "Content/ProMod/Weapons/Field"
MATERIAL = "/Game/ProMod/Materials/Weapons/Field/MI_Field_Hardware"
EDITOR = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
TAG = "FieldSourceSHA256"
FILES = (
    "Sidearm/SKM_Harrier.fbx",
    "SpecOps/SKM_Shrike.fbx",
    "Demolitions/SKM_Osprey.fbx",
    "AlderScope/SM_AlderScope.fbx",
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def asset_path(name):
    return f"{TARGET}/{name}.{name}"


def import_mesh(path, skeletal, colors=False, skeleton=None, replace=False):
    task = ue.AssetImportTask()
    task.filename = str(path)
    task.destination_path = TARGET
    task.destination_name = path.stem
    task.automated = True
    # Only a caller that asks for it, or names the current skeleton, may replace a mesh.
    task.replace_existing = replace or skeleton is not None
    task.save = False
    task.factory = ue.FbxFactory()
    options = ue.FbxImportUI()
    options.automated_import_should_detect_type = False
    options.import_as_skeletal = skeletal
    options.mesh_type_to_import = (ue.FBXImportType.FBXIT_SKELETAL_MESH if skeletal
                                   else ue.FBXImportType.FBXIT_STATIC_MESH)
    options.import_mesh = True
    options.import_materials = options.import_textures = options.import_animations = False
    options.set_editor_property("create_physics_asset", False)
    options.set_editor_property("skeleton", skeleton)
    data = options.skeletal_mesh_import_data if skeletal else options.static_mesh_import_data
    data.convert_scene = data.convert_scene_unit = True
    data.force_front_x_axis = False
    data.import_uniform_scale = 1.0
    data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    if skeletal:
        data.set_editor_property("vertex_color_import_option", ue.VertexColorImportOption.REPLACE)
    else:
        data.auto_generate_collision = False
        if colors:
            data.set_editor_property("vertex_color_import_option", ue.VertexColorImportOption.REPLACE)
    task.options = options
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    meshes = [a for a in task.get_objects() if isinstance(a, (ue.SkeletalMesh, ue.StaticMesh))]
    require(len(meshes) == 1, f"Unexpected import result for {path.name}")
    return meshes[0]


def prepare(path, digest, material):
    name = path.stem
    skeletal = name.startswith("SKM_")
    names = [name, name + "_Skeleton"] if skeletal else [name]
    present = [EDITOR.does_asset_exist(f"{TARGET}/{n}") for n in names]
    on_disk = [(PACKAGES / f"{n}.uasset").exists() for n in names]
    require(present == on_disk and all(present) == any(present), f"Partial destination for {name}")
    new = not any(present)
    mesh = import_mesh(path, skeletal) if new else EDITOR.load_asset(f"{TARGET}/{name}")
    require(isinstance(mesh, ue.SkeletalMesh if skeletal else ue.StaticMesh)
            and mesh.get_path_name() == asset_path(name), f"Unexpected mesh for {name}")
    assets = [mesh]
    if skeletal:
        skeleton = mesh.get_editor_property("skeleton")
        require(skeleton and skeleton.get_path_name() == asset_path(names[1]), f"Wrong rig for {name}")
        assets.insert(0, skeleton)
    source = mesh.get_editor_property("asset_import_data")
    key = "materials" if skeletal else "static_materials"
    slots = mesh.get_editor_property(key)
    require(len(slots) == 1, f"Expected one hardware slot for {name}")
    if new:
        relative = Path(os.path.relpath(path, PACKAGES)).as_posix()
        source.scripted_add_filename(relative, 0, "")
        slot = slots[0].copy()
        slot.set_editor_property("material_interface", material)
        slots[0] = slot
        mesh.set_editor_property(key, slots)
        EDITOR.set_metadata_tag(mesh, TAG, digest)
    require(EDITOR.get_metadata_tag(mesh, TAG) == digest
            and Path(source.get_first_filename()).resolve() == path
            and mesh.get_editor_property(key)[0].get_editor_property("material_interface") == material,
            f"Source or material mismatch for {name}. Inspect in Content Browser.")
    ue.log(f"Field {name} {'new' if new else 'verified'}: {mesh.get_bounds()}")
    return assets if new else []


def main():
    require(PROJECT.parent == Path(__file__).resolve().parents[2], "Run against this checkout only")
    material = EDITOR.load_asset(MATERIAL)
    require(isinstance(material, ue.MaterialInstanceConstant), "Field hardware material missing")
    inputs = {}
    for relative in FILES:
        path = SOURCE / relative
        contents = path.read_bytes()
        require(contents.startswith(b"Kaydara FBX Binary"), f"Invalid FBX or LFS pointer: {path.name}")
        inputs[path] = hashlib.sha256(contents).hexdigest()
    flag = "Interchange.FeatureFlags.Import.Enable"
    previous = ue.SystemLibrary.get_console_variable_bool_value(flag)
    pending = []
    try:
        ue.SystemLibrary.execute_console_command(None, f"{flag} 0")
        for path, digest in inputs.items():
            pending.extend(prepare(path, digest, material))
        for asset in pending:
            require(EDITOR.save_loaded_asset(asset, False), f"Save failed for {asset.get_name()}")
    finally:
        ue.SystemLibrary.execute_console_command(None, f"{flag} {int(previous)}")
    ue.log(f"Field arsenal verified: 4 meshes, 3 skeletons, {len(pending)} packages saved")


if __name__ == "__main__":
    main()
