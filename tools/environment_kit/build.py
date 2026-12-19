"""Generate Foundry in a factory Blender process. Run from the repository root."""
import json
from math import radians
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import modules
import surfaces

SHARED = HERE.parents[1] / "ArtSource/Environments/Shared"
EXPORT = SHARED / "Export"
AUTHOR = "Call Of ProMod Environment Team"
PROVENANCE = dict(author=AUTHOR, license="Internal project use only", redistribution="local-only",
                  attribution="Retain team credit and this provenance record.")


def cm(v):
    return [round(100*x, 3) for x in v]


def vector(xyz):
    return Vector(xyz) / 100


def mesh_for(part, materials):
    """Build disconnected, closed solids. Bevel before projecting UVs onto each face."""
    bm = bmesh.new()
    slots = []
    for key, pos, size, bevel, tilt, sides in part.solids:
        if key not in slots:
            slots.append(key)
        transform = Matrix.Translation(vector(pos)) @ Euler(tuple(map(radians, tilt))).to_matrix().to_4x4()
        if sides:
            radius = size[0] / 100
            verts = bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=radius,
                                          radius2=radius, depth=size[2]/100, matrix=transform)["verts"]
        else:
            scale = Matrix.Diagonal(vector(size)).to_4x4()
            verts = bmesh.ops.create_cube(bm, size=1, matrix=transform @ scale)["verts"]
        for v in verts:
            for face in v.link_faces:
                face.material_index = slots.index(key)
        if bevel:
            edges = dict.fromkeys(e for v in verts for e in v.link_edges)
            bmesh.ops.bevel(bm, geom=[*verts, *edges], offset=bevel/100,
                            segments=1, affect="EDGES", material=slots.index(key))
    # BMesh can start a circular cap on any vertex. Anchor its fan at the
    # lexicographically first point so independent exports use the same diagonals.
    for cap in [f for f in bm.faces if len(f.verts) > 4]:
        ring = list(cap.verts)
        first = min(range(len(ring)), key=lambda i: tuple(ring[i].co))
        ring = ring[first:] + ring[:first]
        index = cap.material_index
        bm.faces.remove(cap)
        for a, b in zip(ring[1:], ring[2:]):
            bm.faces.new((ring[0], a, b)).material_index = index
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="FIXED")
    bm.normal_update()
    uv = bm.loops.layers.uv.new("UVMap")
    for face in bm.faces:
        axis = max(range(3), key=lambda i: abs(face.normal[i]))
        u, v = ((1, 2), (0, 2), (0, 1))[axis]
        scale = surfaces.FINISHES[slots[face.material_index]][3]
        for loop in face.loops:
            point = loop.vert.co
            loop[uv].uv = (point[u]/scale, point[v]/scale)
    mesh = bpy.data.meshes.new("SM_EK_" + part.key)
    for slot in slots:
        mesh.materials.append(materials[slot])
    bm.to_mesh(mesh)
    bm.free()
    if mesh.validate() or any(poly.area < 1e-10 for poly in mesh.polygons):
        raise ValueError(f"{mesh.name} contains invalid geometry")
    return mesh


def collision(scene, obj, boxes):
    for i, box in enumerate(boxes):
        name = f"UBX_{obj.name}_{i:02d}"
        mesh = bpy.data.meshes.new(name)
        bm = bmesh.new()
        transform = Matrix.Translation(vector(box["center_cm"])) @ Matrix.Diagonal(vector(box["size_cm"])).to_4x4()
        bmesh.ops.create_cube(bm, size=1, matrix=transform)
        bm.to_mesh(mesh)
        bm.free()
        hull = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(hull)
        hull.select_set(True)
        yield hull


def export_mesh(scene, obj, part):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    hulls = list(collision(scene, obj, part.boxes))
    filename = obj.name + ".fbx"
    status = bpy.ops.export_scene.fbx(
        filepath=str(EXPORT / filename), use_selection=True, axis_forward="-Y", axis_up="Z",
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", bake_anim=False,
        use_mesh_modifiers=False, mesh_smooth_type="FACE", object_types={"MESH"}, path_mode="STRIP")
    if "FINISHED" not in status:
        raise RuntimeError(filename)
    for hull in hulls:
        bpy.data.meshes.remove(hull.data, do_unlink=True)
    return dict(name=obj.name, file=filename, size_cm=cm(obj.dimensions),
                nominal_size_cm=modules.NOMINAL[part.key], pivot="bottom_center",
                materials=[m.name for m in obj.data.materials], triangles=len(obj.data.polygons),
                collision="box" if len(part.boxes) == 1 else "boxes", collision_boxes=part.boxes,
                category=part.group, use=part.use,
                provenance=dict(PROVENANCE, origin=f"Original tools/environment_kit/modules.py#{part.key}",
                                modifications="Bevelled, UV mapped and triangulated for static mesh import."))


def prepare_material(key):
    color, roughness, metallic, tile = surfaces.FINISHES[key]
    base = [round(((c / 255 + .055) / 1.055) ** 2.4, 6) for c in bytes.fromhex(color)]
    mat = bpy.data.materials.new("M_EK_" + key)
    mat.diffuse_color = (*base, 1)
    mat.roughness, mat.metallic = roughness, metallic
    surfaces.write_maps(EXPORT, key)
    return mat, dict(name=mat.name, base_color=base, roughness=roughness, metallic=metallic,
                     base_color_file=f"T_EK_{key}_BC.png", normal_file=f"T_EK_{key}_N.png",
                     orm_file=f"T_EK_{key}_ORM.png", tile_cm=round(100*tile),
                     provenance=dict(PROVENANCE, origin=f"Original tools/environment_kit/surfaces.py#{key}",
                                     modifications="Procedural seamless RGB8 base color, DirectX normal and ORM."))


def build():
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Run in background with --factory-startup")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    EXPORT.mkdir(parents=True, exist_ok=True)
    manifest = dict(version=1, units="cm", grid_cm=10, materials=[], meshes=[])
    objects, materials = {}, {}
    for key in surfaces.FINISHES:
        materials[key], record = prepare_material(key)
        manifest["materials"].append(record)
    for part in modules.parts():
        mesh = mesh_for(part, materials)
        obj = objects[part.key] = bpy.data.objects.new(mesh.name, mesh)
        scene.collection.objects.link(obj)
        bpy.context.view_layer.update()
        manifest["meshes"].append(export_mesh(scene, obj, part))
    (EXPORT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("FOUNDRY export", len(objects), "meshes,", len(materials), "materials")
    return objects, materials, manifest


if __name__ == "__main__":
    build()
