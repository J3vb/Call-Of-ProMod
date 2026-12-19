"""Check Osprey.blend and its skeletal FBX in a fresh Blender scene."""

from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify import PIVOTS, SOURCE, close, import_fbx, mesh_state, objects, require, skeleton

FOLDER = SOURCE / "Weapons" / "Demolitions"
OSPREY_PIVOTS = dict(PIVOTS, muzzle=(60, 0, 7), pump=(21, 0, 3))
LIMIT = 21_000


def check_atlas(material):
    """Validate the portable references even in a pointer-only LFS checkout."""
    images = [node.image for node in material.node_tree.nodes if node.type == 'TEX_IMAGE']
    expected = {f"//../../Materials/T_Field_{key}.png" for key in ("BC", "N", "ORM")}
    require(len(images) == 3 and all(images), "Expected three Field maps")
    require({img.filepath.replace("\\", "/") for img in images} == expected,
            "Missing or non-portable Field references")
    for img in images:
        space = 'sRGB' if img.filepath.endswith('_BC.png') else 'Non-Color'
        require(img.colorspace_settings.name == space, f"Wrong color space on {img.name}")
        path = Path(bpy.path.abspath(img.filepath))
        with path.open("rb") as stream:
            if stream.readline(64).strip() == b"version https://git-lfs.github.com/spec/v1":
                print(f"  {img.name} LFS pointer, checked reference only")
                continue
        require(tuple(img.size) in {(2048, 2048), (4096, 4096)}, f"Invalid texture {img.name}")


def inspect_mesh(rig, master=False):
    obj, = objects('MESH')
    require(obj.name == "SKM_Osprey", f"Unexpected mesh {obj.name}")
    require(not bpy.data.actions, "Unexpected animation")
    require(list(obj.data.uv_layers.keys()) == ["FieldTrim"], "Expected one FieldTrim UV map")
    if master:
        check_atlas(obj.data.materials[0])
    # check_atlas handles the pointer-only case separately from the geometry checks.
    points, indices, uv, skin, normals, _ = mesh_state(obj, rig, source=False)
    require(len(uv) <= LIMIT, f"{len(uv)} triangles exceeds {LIMIT}")
    require(all(len(row) == 1 for row in skin), "Expected one bone per vertex")
    require(any(row[0][0] == "pump" for row in skin), "Missing pump weights")
    return points, indices, uv, skin, normals


def main():
    bpy.ops.wm.open_mainfile(filepath=str(FOLDER / "Osprey.blend"), load_ui=False, use_scripts=False)
    close(bpy.context.scene.unit_settings.scale_length, .01, "Expected centimetres", 1e-6)
    rig, parents, bind = skeleton()
    require(parents == {name: None if name == "root" else "root" for name in OSPREY_PIVOTS},
            "Unexpected Osprey hierarchy")
    for name, position in OSPREY_PIVOTS.items():
        close(bind[name][:3, 3], position, f"Unexpected pivot {name}")
        axis = (0, 1, 0) if name == "root" else (1, 0, 0)
        close(bind[name][:3, 1], axis, f"Unexpected bone direction {name}")
    points, indices, uv, skin, normals = inspect_mesh(rig, master=True)

    rig, imported = import_fbx(FOLDER / "SKM_Osprey.fbx", parents)
    for name, matrix in bind.items():
        close(imported[name], matrix, f"Changed rest matrix {name}")
    got, faces, coords, weights, shading = inspect_mesh(rig)
    close(got, points, "Changed vertex positions")
    require(np.array_equal(indices, faces), "Changed connectivity")
    close(coords, uv, "Changed trim UVs", 1e-6)
    require(skin == weights, "Changed skin weights")
    dot = np.einsum("ij,ij->i", normals, shading)
    require(dot.min() > .999, f"Changed split normal at corner {dot.argmin()}")
    extent = " x ".join(f"{n:.3f}" for n in np.ptp(got, axis=0))
    print(f"Osprey FBX passed | XYZ {extent} cm | {len(got)} vertices | {len(coords)}/{LIMIT} tris")
    print(f"  {len(imported)} bones | 1 weight per vertex | 1 MI_Field slot | 1 FieldTrim UV map")
    print(f"  Max XYZ delta {np.abs(got - points).max():.7f} cm | "
          f"max UV delta {np.abs(coords - uv).max():.8f} | min normal dot {dot.min():.7f}")


if __name__ == "__main__":
    main()
