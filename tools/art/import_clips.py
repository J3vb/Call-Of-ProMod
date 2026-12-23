"""Import or refresh every clip in Unreal: the shared operator clips and those that each weapon brings.

Run in the UE 5.9 editor or a Python commandlet, after update_field.py and after the weapon meshes.
Skeletons and meshes keep their packages. See docs/art/WeaponClips.md.
"""

from pathlib import Path
import sys

import unreal as ue

HERE = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).parent / "tools/art"
sys.path.insert(0, str(HERE))
from import_body import clip, require
from import_field import CHAR, EDITOR, GUN, SOURCE

OWN = SOURCE / "Weapons/Clips"


def skeleton(package):
    mesh = EDITOR.load_asset(package) if EDITOR.does_asset_exist(package) else None
    return mesh.get_editor_property("skeleton") if isinstance(mesh, ue.SkeletalMesh) else None


def plan():
    """Each source with its skeleton and frame rate. Weapons without an imported mesh wait for the next run."""
    operator = skeleton(f"{CHAR}/SKM_FieldModern_Body")
    require(operator, "Import the operators first")
    shared = sorted((SOURCE / "Characters/Animations").glob("AS_Field*.fbx"))
    require(len(shared) >= 28, f"Expected the shared clips, found {len(shared)}")
    rows = [(path, operator, 30) for path in shared]
    for gun in ("Alder", "Kestrel"):
        rows.append((SOURCE / "Weapons/Animations" / f"AS_{gun}_Reload{gun}.fbx", skeleton(f"{GUN}/SKM_{gun}"), 30))
    for folder in sorted(path for path in OWN.glob("*") if path.is_dir()):
        gun = skeleton(f"{GUN}/SKM_{folder.name}")
        if not gun:
            ue.log_warning(f"No mesh for {folder.name}. Its clips are skipped.")
            continue
        arms = sorted(folder.glob(f"AS_FieldFP_{folder.name}*.fbx"))
        names = {path.stem.removeprefix("AS_FieldFP_") for path in arms}
        parts = [folder / f"AS_{name}.fbx" for name in sorted(names)]
        require(f"{folder.name}_Hold" in names, f"{folder.name} has no Hold clip")
        require(all(path.is_file() for path in parts), f"{folder.name} misses clips for the weapon")
        for path in (*arms, *parts):
            # Shots are short and use twice the frame rate.
            rows.append((path, operator if path in arms else gun, 60 if "_Fire" in path.stem else 30))
    for path, _, _ in rows:
        with path.open("rb") as stream:
            require(stream.read(18) == b"Kaydara FBX Binary", f"Git LFS pointer instead of a clip: {path.name}")
    return rows


def main():
    rows = plan()
    flag = "Interchange.FeatureFlags.Import.Enable"
    previous = ue.SystemLibrary.get_console_variable_bool_value(flag)
    ue.SystemLibrary.execute_console_command(None, f"{flag} 0")
    try:
        changed = [clip(path, rig, rate) for path, rig, rate in rows]
        for asset in changed:
            require(EDITOR.save_loaded_asset(asset, False), f"Save failed {asset.get_name()}")
        ue.log(f"CLIPS IMPORTED {len(changed)}")
    finally:
        ue.SystemLibrary.execute_console_command(None, f"{flag} {int(previous)}")


if __name__ == "__main__":
    main()
