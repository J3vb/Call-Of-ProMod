"""Blender round trip. Check local exports and compare with the actual asset library."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build
import modules
import surfaces

SHARED = Path(__file__).resolve().parents[2] / "ArtSource/Environments/Shared"
EXPORT = SHARED / "Export"
LIBRARY = SHARED / "Library/Foundry.blend"
PROOFS = ("Kiosk", "Loading")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_bounds(obj, center, size):
    bounds = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]) * 100
    hi, lo = bounds.max(0), bounds.min(0)
    require(np.allclose(hi-lo, size, atol=.005) and np.allclose((hi+lo)/2, center, atol=.005),
            f"{obj.name} wrong extent or origin {lo}, {hi}")


def signature(mesh):
    """Compare oriented triangles, slot assignments and UVs despite importer reordering."""
    layer = mesh.uv_layers.active.data
    corners = [tuple(round(n, 4) for n in (*mesh.vertices[loop.vertex_index].co, *layer[i].uv))
               for i, loop in enumerate(mesh.loops)]
    triangles = []
    for face in mesh.polygons:
        a, b, c = (corners[i] for i in face.loop_indices)
        triangles.append((mesh.materials[face.material_index].name, min((a, b, c), (b, c, a), (c, a, b))))
    return sorted(triangles)


def round_trip(record):
    name = record["name"]
    path = EXPORT / record["file"]
    require(path.name == name + ".fbx" and path.parent == EXPORT, name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_image_search=False, use_anim=False)
    objects = bpy.context.scene.objects
    obj = objects[name]
    mesh = obj.data
    require(len(objects) == 1 + len(record["collision_boxes"]), name + " unexpected objects")
    require(np.allclose(np.array(obj.matrix_world), np.eye(4), atol=1e-5), name + " unapplied transform")
    check_bounds(obj, [0, 0, record["size_cm"][2]/2], record["size_cm"])
    require([m.name for m in mesh.materials] == record["materials"], name + " changed slots")
    require({p.material_index for p in mesh.polygons} == set(range(len(mesh.materials))), name + " unused slot")
    require(len(mesh.polygons) == record["triangles"] and all(len(p.vertices) == 3 and p.area > 1e-10
            for p in mesh.polygons), name + " topology")
    uv = np.array([tuple(item.uv) for item in mesh.uv_layers.active.data]).reshape(-1, 3, 2)
    a, b = uv[:, 1]-uv[:, 0], uv[:, 2]-uv[:, 0]
    require(np.isfinite(uv).all() and (abs(a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]) > 1e-11).all(),
            name + " invalid triangle UV")
    for i, box in enumerate(record["collision_boxes"]):
        hull = objects[f"UBX_{name}_{i:02d}"]
        require(len(hull.data.vertices) == 8, hull.name + " invalid box")
        check_bounds(hull, box["center_cm"], box["size_cm"])
    print("Round trip", name, record["size_cm"], record["triangles"], "triangles",
          len(objects)-1, "boxes")
    return signature(mesh)


def matches_texture(image, path):
    if not image.packed_file:
        return False
    if image.packed_file.data == path.read_bytes():
        return True
    # Different PNG compressors can encode exactly the same samples.
    candidate = bpy.data.images.load(str(path), check_existing=False)
    try:
        candidate.colorspace_settings.name = image.colorspace_settings.name
        if tuple(image.size) != tuple(candidate.size):
            return False
        pixels = np.empty(len(image.pixels), dtype=np.float32)
        other = np.empty_like(pixels)
        image.pixels.foreach_get(pixels)
        candidate.pixels.foreach_get(other)
        return np.array_equal(pixels, other)
    finally:
        bpy.data.images.remove(candidate)


def check_library(data, exported):
    with bpy.data.libraries.load(str(LIBRARY), link=True, assets_only=True) as (source, target):
        require(set(source.objects) == set(exported), "Asset Browser object list")
        require(set(source.materials) == {m["name"] for m in data["materials"]}, "Asset Browser materials")
    bpy.ops.wm.open_mainfile(filepath=str(LIBRARY), load_ui=False, use_scripts=False)
    ids = {line.split(":")[0] for line in (LIBRARY.parent / "blender_assets.cats.txt").read_text().splitlines()
           if line.count(":") == 2}
    for records, items in [(data["meshes"], bpy.data.objects), (data["materials"], bpy.data.materials)]:
        assets = [obj for obj in items if obj.asset_data]
        require({obj.name for obj in assets} == {rec["name"] for rec in records}, "Incomplete browser catalogue")
        for record in records:
            asset = items[record["name"]]
            require(asset.asset_data.catalog_id in ids and asset.preview.image_size[0] >= 128,
                    asset.name + " missing metadata")
            if "triangles" in record:
                require(signature(asset.data) == exported[asset.name], asset.name + " stale geometry or UVs")
                check_bounds(asset, [0, 0, record["size_cm"][2]/2], record["size_cm"])
            else:
                images = {node.image.name: node.image for node in asset.node_tree.nodes if node.type == "TEX_IMAGE"}
                for k in ("base_color_file", "normal_file", "orm_file"):
                    filename = record[k]
                    image = images[filename]
                    require(matches_texture(image, EXPORT / filename),
                            filename + " stale or external")
                    require(image.colorspace_settings.name == ("sRGB" if k == "base_color_file" else "Non-Color"),
                            filename + " wrong color space")
    # A library saved in the same process as its FBX can mask non-deterministic
    # cap triangulation. Exercise the recipes again in this independent process.
    materials = {key: bpy.data.materials["M_EK_" + key] for key in surfaces.FINISHES}
    for part in modules.parts():
        mesh = build.mesh_for(part, materials)
        require(signature(mesh) == exported["SM_EK_" + part.key], part.key + " differs on rebuild")
        bpy.data.meshes.remove(mesh)
    bpy.ops.wm.open_mainfile(filepath=str(SHARED / "Examples.blend"), load_ui=False, use_scripts=False)
    for name in PROOFS:
        scene = bpy.data.scenes[name]
        meshes = [o.data for o in scene.objects if o.type == "MESH" and o.data.library]
        require({m.name for m in meshes} == {rec["name"] for rec in data["meshes"]}, name + " modules")
        require(all(m.library.filepath.replace("\\", "/") == "//Library/Foundry.blend" and not m.is_missing for m in meshes),
                name + " broken library link")
        require(len(set(meshes)) == len(data["meshes"]) < len(meshes), name + " missing instances")
        print(name, len(meshes), "placements of", len(set(meshes)), "linked meshes")


def main():
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Run in background with --factory-startup")
    data = json.loads((EXPORT / "manifest.json").read_text(encoding="utf-8"))
    require(data["version"] == 1 and data["units"] == "cm" and data["grid_cm"] == 10, "Units or version")
    for item in data["meshes"] + data["materials"]:
        require(item["provenance"]["redistribution"] == "local-only", item["name"] + " rights")
    exported = {record["name"]: round_trip(record) for record in data["meshes"]}
    if "export-only" not in sys.argv:
        check_library(data, exported)
    print("FOUNDRY verified")


if __name__ == "__main__":
    main()
