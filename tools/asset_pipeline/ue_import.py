"""Run inside the UE Python commandlet. Save only verified, newly imported textures."""

import json
import os
from pathlib import Path
import sys

if __name__ == "__main__":
    import unreal
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from asset_pipeline import plan
else:
    from . import plan

TAG = "ProModImportV1"


def check_destination(root, target, existing):
    # Also detect unregistered packages and maps, including unhydrated LFS pointers.
    relative = "CallOfProMod/Content/" + target.removeprefix("/Game/")
    for suffix in (".umap", ".uasset", ".uexp", ".ubulk", ".uptnl"):
        path = plan.checked_path(root, relative + suffix)
        if suffix == ".umap" or not existing:
            plan.require(not path.exists(), f"package conflict: {target}{suffix}")


def is_expected_texture(ue, texture, target):
    name = target.rsplit("/", 1)[-1]
    return isinstance(texture, ue.Texture2D) and texture.get_path_name() == f"{target}.{name}"


def check_existing(ue, subsystem, root, entry):
    target = entry["target"]
    exists = subsystem.does_asset_exist(target)
    check_destination(root, target, exists)
    if not exists:
        return False

    texture = subsystem.load_asset(target)
    plan.require(is_expected_texture(ue, texture, target)
                 and subsystem.get_metadata_tag(texture, TAG) == plan.digest(entry),
                 f"refusing to replace existing asset: {target}")
    return True


def import_textures(ue, reviewed, root):
    subsystem = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    tools = ue.AssetToolsHelpers.get_asset_tools()
    assets = reviewed["assets"]
    # Reject known conflicts before creating the first package.
    for entry in assets:
        check_existing(ue, subsystem, root, entry)

    results = {}
    for entry in assets:
        target = entry["target"]
        directory, name = target.rsplit("/", 1)
        plan.require(plan.source_hash(root, entry["source"], entry["type"]) == entry["sha256"],
                     f"source changed: {target}")
        if check_existing(ue, subsystem, root, entry):
            results[target] = "verified"
            continue

        task = ue.AssetImportTask()
        task.set_editor_property("filename", str(root / entry["source"]))
        task.set_editor_property("destination_path", directory)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("factory", ue.TextureFactory())
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", False)
        task.set_editor_property("save", False)
        tools.import_asset_tasks([task])
        objects = task.get_objects()
        plan.require(len(objects) == 1 and is_expected_texture(ue, objects[0], target),
                     f"unexpected import output for {target}, refusing to save")
        check_destination(root, target, existing=False)
        texture = objects[0]
        subsystem.set_metadata_tag(texture, TAG, plan.digest(entry))
        plan.require(subsystem.save_loaded_asset(texture, False), f"save failed: {target}")
        results[target] = "created"
    return results


def execute(ue):
    project = ue.Paths.convert_relative_path_to_full(ue.Paths.get_project_file_path())
    plan.require(Path(project).resolve() == plan.PROJECT, "wrong project")
    plan.require(ue.SystemLibrary.get_engine_version().startswith("5.9."), "wrong engine")
    reviewed = plan.approved_plan(Path(os.environ["PROMOD_MANIFEST"]), os.environ["PROMOD_APPROVAL"])
    results = import_textures(ue, reviewed, plan.ROOT)
    with Path(os.environ["PROMOD_RECEIPT"]).open("x", encoding="utf-8") as stream:
        json.dump({"plan_sha256": reviewed["plan_sha256"], "results": results}, stream)


if __name__ == "__main__":
    execute(unreal)
