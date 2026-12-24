"""Give the existing Crash materials the shine from finish.py.

Run with -ExecutePythonScript in UE 5.9 and the path of this file in the repository.
It only changes the roughness of glass, metal, paint and wire. A second run saves nothing.
"""
from pathlib import Path
import sys

import unreal as ue

HERE = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).parent/"ArtSource/Environments/Crash"
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa")]
import district
import finish

ASSETS = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
GRAPH = ue.MaterialEditingLibrary

kit = district.build()
used = sorted({slot for part in kit.parts.values() for slot in part["slots"]})
changed = []
for key in used:
    kind = kit.materials[key][1]
    value = finish.roughness(key, kind)
    if value == .9 or kind == "sky":
        continue
    material = ASSETS.load_asset(f"/Game/ProMod/Maps/Crash/Surfaces/M_{key}")
    if not isinstance(material, ue.Material):
        raise RuntimeError(f"Missing material {key}")
    node = GRAPH.get_material_property_input_node(material, ue.MaterialProperty.MP_ROUGHNESS)
    if not isinstance(node, ue.MaterialExpressionConstant):
        raise RuntimeError(f"Unexpected roughness graph in {key}")
    before = node.get_editor_property("r")
    if abs(before-value) > .001:
        node.set_editor_property("r", value)
        GRAPH.recompile_material(material)
        changed.append(material)
        ue.log(f"CRASH FINISH {key}: {before:.2f} to {value:.2f}")
# Check every material before the first one is saved.
if changed and not ASSETS.save_loaded_assets(changed, False):
    raise RuntimeError("Saving the materials failed")
ue.log(f"CRASH FINISH READY saved={len(changed)}")
