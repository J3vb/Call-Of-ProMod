"""Distance meshes. Drop small loose shells first, then collapse the rest."""

from math import radians

import bmesh
import bpy


def islands(bm):
    seen, found = set(), []
    for start in bm.verts:
        if start in seen:
            continue
        seen.add(start)
        queue, shell = [start], []
        while queue:
            vert = queue.pop()
            shell.append(vert)
            for edge in vert.link_edges:
                other = edge.other_vert(vert)
                if other not in seen:
                    seen.add(other)
                    queue.append(other)
        found.append(shell)
    return found


def extent(shell):
    return sum((max(v.co[k] for v in shell) - min(v.co[k] for v in shell)) ** 2 for k in range(3)) ** .5


def reduce(obj, target, smallest):
    """Simplify in place. Shells stay rigid, so skin weights never mix."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    small = [v for shell in islands(bm) if extent(shell) < smallest for v in shell]
    bmesh.ops.delete(bm, geom=small, context='VERTS')
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.polygons) > target:
        # The source is triangulated, so faces and triangles are the same count.
        modifier = obj.modifiers.new("Reduce", 'DECIMATE')
        modifier.ratio = target / len(mesh.polygons)
        modifier.use_collapse_triangulate = True
        with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
            bpy.ops.object.modifier_move_to_index(modifier=modifier.name, index=0)
            bpy.ops.object.modifier_apply(modifier=modifier.name)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=list(bm.edges))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.normal_update()
    for edge in bm.edges:
        edge.smooth = edge.is_manifold and edge.calc_face_angle(0) < radians(50)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    # Collapsing a thin plate can leave two copies of one face. Drop them.
    mesh.validate()
    if mesh.validate():
        raise ValueError(f"{obj.name} needed repair after reduction")
    return len(mesh.polygons)
