"""Import or refresh the world-body clips in Unreal. Skeletons and meshes keep their packages.

Run in the UE 5.9 editor or a Python commandlet after build_body.py. See docs/art/Body.md.
"""

from pathlib import Path
import sys

import unreal as ue

HERE = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).parent / "tools/art"
sys.path.insert(0, str(HERE))
from import_field import ANIM, CHAR, EDITOR, SOURCE, TOOLS, set_source


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def options(skeleton, rate):
    ui = ue.FbxImportUI()
    for key, value in dict(automated_import_should_detect_type=False, import_as_skeletal=True, import_mesh=False,
                           mesh_type_to_import=ue.FBXImportType.FBXIT_ANIMATION, import_animations=True,
                           import_materials=False, import_textures=False, create_physics_asset=False,
                           skeleton=skeleton).items():
        ui.set_editor_property(key, value)
    data = ui.get_editor_property("anim_sequence_import_data")
    for key, value in dict(convert_scene=True, force_front_x_axis=False, convert_scene_unit=True,
                           import_uniform_scale=1.0, use_default_sample_rate=rate == 30,
                           custom_sample_rate=rate).items():
        data.set_editor_property(key, value)
    return ui


def clip(path, skeleton, rate=30):
    task = ue.AssetImportTask()
    for key, value in dict(filename=str(path), destination_path=ANIM, destination_name=path.stem, automated=True,
                           replace_existing=True, save=False, factory=ue.FbxFactory(),
                           options=options(skeleton, rate)).items():
        task.set_editor_property(key, value)
    TOOLS.import_asset_tasks([task])
    asset = EDITOR.load_asset(f"{ANIM}/{path.stem}")
    require(isinstance(asset, ue.AnimSequence), f"Import failed for {path.name}")
    require(asset.get_editor_property("skeleton") == skeleton, f"{path.stem} uses another skeleton")
    set_source(asset, path, ANIM)
    return asset


def main():
    paths = [path for prefix in ("Walk?*", "Crouch?*", "Crawl?", "Climb", "Dash", "Fall*", "Mantle", "Vault", "Kneel")
             for path in sorted((SOURCE / "Characters/Animations").glob(f"AS_Field_{prefix}.fbx"))]
    require(len(paths) == 29, f"Expected 29 clips, found {len(paths)}")
    for path in paths:
        with path.open("rb") as stream:
            require(stream.read(18) == b"Kaydara FBX Binary", f"Git LFS pointer instead of a clip: {path.name}")
    skeleton = EDITOR.load_asset(f"{CHAR}/SKM_FieldModern_Body").get_editor_property("skeleton")
    flag = "Interchange.FeatureFlags.Import.Enable"
    previous = ue.SystemLibrary.get_console_variable_bool_value(flag)
    ue.SystemLibrary.execute_console_command(None, f"{flag} 0")
    try:
        changed = [clip(path, skeleton) for path in paths]
        for asset in changed:
            require(EDITOR.save_loaded_asset(asset, False), f"Save failed {asset.get_name()}")
        ue.log(f"BODY CLIPS IMPORTED {len(changed)}")
    finally:
        ue.SystemLibrary.execute_console_command(None, f"{flag} {int(previous)}")


if __name__ == "__main__":
    main()
