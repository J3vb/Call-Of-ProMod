"""Generate original Field skeletal modules, companion .blend files and baked clips."""

from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import alder
import arms
import factions
from geometry import Geometry
import kestrel
import motion
import operator_mesh
import outfit_skin

ART = HERE.parents[1] / "ArtSource"
GUNS = {"Alder": alder, "Kestrel": kestrel}
OUTFITS = factions.OUTFITS
# Share of the LOD1 triangles kept at the two far levels.
FAR = {2: .42, 3: .14}
# Share of the near triangles kept at LOD1 of a baked outfit.
NEAR = .72


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = .01
    scene.unit_settings.length_unit = 'CENTIMETERS'
    scene.render.fps = 30
    scene.render.filepath = "//renders/"
    scene.frame_start = 1
    return scene


def skeleton(name):
    # A horizontal root keeps FBX readers from welding the translating pelvis
    # to the root tail when they infer bone lengths from child positions.
    bones = {"root": ((0, 0, 0), (0, 5, 0), None)}
    if name in GUNS:
        pivots = dict(bolt=(0, 0, 7), magazine=(10, 0, 3), trigger=(5, 0, 3),
                      sight=(0, 0, 12), support_l=(21, 0, 3), muzzle=GUNS[name].MUZZLE)
        for key, (x, y, z) in pivots.items():
            bones[key] = (x, y, z), (x + 2, y, z), "root"
    else:
        bones.update({
            "pelvis": ((0, 0, 94), (0, 0, 99), "root"),
            "spine_01": ((0, 0, 99), (0, 0, 115), "pelvis"),
            "spine_02": ((0, 0, 115), (0, 0, 130), "spine_01"),
            "spine_03": ((0, 0, 130), (0, 0, 147), "spine_02"),
            "neck_01": ((0, 0, 147), (0, 0, 154), "spine_03"),
            "head": ((0, 0, 154), (0, 0, 174), "neck_01"),
            "kit_back": ((-15, 0, 130), (-15, 0, 137), "spine_03"),
        })
        for s, sign in (("_l", 1), ("_r", -1)):
            bones["clavicle" + s] = (0, 4 * sign, 141), (3, 19 * sign, 141), "spine_03"
            knee = 2, 11 * sign, 51
            ankle = 0, 12 * sign, 9
            toe = 15, 12 * sign, 4
            bones["thigh" + s] = (0, 10 * sign, 92), knee, "pelvis"
            bones["calf" + s] = knee, ankle, "thigh" + s
            bones["foot" + s] = ankle, toe, "calf" + s
            bones["ball" + s] = toe, (21, 12 * sign, 4), "foot" + s
        bones.update(arms.BONES)
        bones["weapon_r"] = (33, -12, 134), (38, -12, 134), "hand_r"

    rig = bpy.data.objects.new("Armature", bpy.data.armatures.new("SK_" + name))
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for key, (head, tail, parent) in bones.items():
        bone = rig.data.edit_bones.new(key)
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = rig.data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.data.display_type = 'STICK'
    rig.animation_data_create()
    return rig


def shade(material, operator, stem="T_Field"):
    material.use_nodes = True
    nodes = material.node_tree.nodes
    link = material.node_tree.links.new
    shader = nodes.get("Principled BSDF")
    maps = {}
    for i, key in enumerate(("BC", "ORM", "N")):
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(ART / "Materials" / f"{stem}_{key}.png"), check_existing=True)
        if key != "BC":
            tex.image.colorspace_settings.name = 'Non-Color'
        tex.location = -850, 300 - i * 320
        maps[key] = tex.outputs["Color"]
    nodes.active = maps["BC"].node
    split = nodes.new("ShaderNodeSeparateColor")
    split.location = -430, 0
    normal = nodes.new("ShaderNodeNormalMap")
    normal.location = -430, -300
    base = maps["BC"]
    if operator:
        wear = nodes.new("ShaderNodeVertexColor")
        wear.layer_name = "FieldWear"
        wear.location = -850, 580
        multiply = nodes.new("ShaderNodeMixRGB")
        multiply.blend_type = 'MULTIPLY'
        multiply.inputs[0].default_value = 1
        multiply.location = -430, 360
        link(base, multiply.inputs[1])
        link(wear.outputs["Color"], multiply.inputs[2])
        base = multiply.outputs["Color"]
        nodes.active = maps["BC"].node
    link(base, shader.inputs["Base Color"])
    link(maps["ORM"], split.inputs[0])
    link(split.outputs[1], shader.inputs["Roughness"])
    link(split.outputs[2], shader.inputs["Metallic"])
    link(maps["N"], normal.inputs["Color"])
    link(normal.outputs[0], shader.inputs["Normal"])


def assemble(name, material, reduced=False, kit=None, headgear=None):
    g = Geometry(reduced, kit)
    g.headgear = headgear
    rig = skeleton(name)
    if name in GUNS:
        GUNS[name].build(g)
    elif name in factions.EXTRA:
        factions.build(name, g)
    else:
        modern = name == "FieldModern"
        operator_mesh.build(g, modern)
        arms.build(g, modern or g.kit == 'militia')
    meshes = []
    for group in g.parts:
        asset = "SKM_" + (group if name in GUNS else name + "_" + group)
        if reduced:
            asset += "_LOD1"
        mesh = g.bind(group, asset, rig, material)
        print(asset, len(mesh.data.polygons), "triangles", flush=True)
        meshes.append(mesh)
    return rig, meshes


def export(path, objects, animated=False):
    path.parent.mkdir(exist_ok=True, parents=True)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    result = bpy.ops.export_scene.fbx(
        filepath=str(path), use_selection=True, axis_forward='-Y', axis_up='Z',
        use_mesh_modifiers=False, mesh_smooth_type='FACE', add_leaf_bones=False, colors_type='LINEAR',
        bake_anim=animated, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False,
        bake_anim_simplify_factor=0, path_mode='STRIP', use_custom_props=False)
    if 'FINISHED' not in result:
        raise RuntimeError(f"FBX export failed for {path.name}")


def build(name):
    scene = clear()
    folder = ART / ("Weapons" if name in GUNS else "Characters")
    material = bpy.data.materials.new("MI_Field")
    rig, meshes = assemble(name, material)
    baked = factions.skinned(name)
    if baked:
        # A draft bakes small and quick, for looking at shapes.
        draft = "draft" in sys.argv
        outfit_skin.bake(name, meshes, *((1024, 4) if draft else ()))
    # Export an untextured slot. Resolve the common atlas once in the editor.
    for obj in meshes:
        export(folder / (obj.name + ".fbx"), [rig, obj])
    kinds = (name,) if name in GUNS else ("Field", "FieldFP")
    for kind in kinds:
        for clip, action in motion.create_actions(rig, kind).items():
            rig.animation_data.action = action
            scene.frame_end = int(action.frame_range[1])
            scene.frame_set(1)
            if name in GUNS or name == "FieldModern":  # Every outfit shares these tracks.
                export(folder / "Animations" / f"AS_{kind}_{clip}.fbx", [rig], animated=True)
    shade(material, name not in GUNS, f"T_{name}" if baked else "T_Field")
    default = "AN_" + name + "_Reload" + name if name in GUNS else "AN_Field_Idle"
    rig.animation_data.action = bpy.data.actions[default]
    scene.frame_end = int(rig.animation_data.action.frame_range[1])
    scene.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    # The factory viewport only shows the feet when the model uses centimetres.
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.color_type = 'TEXTURE'
            view = space.region_3d
            view.view_perspective = 'ORTHO'
            if name in GUNS:
                view.view_location = ((GUNS[name].MUZZLE[0] - 27) / 2, 0, 0)
                view.view_distance = 85
                view.view_rotation = Vector((-.1, 1, -.14)).to_track_quat('-Z', 'Y')
            else:
                view.view_location = (6, 0, 91)
                view.view_distance = 225
                view.view_rotation = Vector((-1, .6, -.1)).to_track_quat('-Z', 'Y')
    save(folder / (name + ".blend"))


def save(path):
    # The factory Shading workspace stores the current home folder in its
    # file browser independently of the external image paths.
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params:
                    space.params.directory = b"//"
    # Relative paths keep the master sources portable across checkouts.
    for image in bpy.data.images:
        if image.source == 'FILE':
            image.filepath = "//../Materials/" + image.name
    bpy.ops.wm.save_as_mainfile(filepath=str(path), relative_remap=False, compress=True)


def build_head(name, head):
    """One extra headgear module with its own small texture set, baked on the full outfit."""
    clear()
    material = bpy.data.materials.new("MI_Field")
    rig, meshes = assemble(name, material, headgear=head)
    helmet, = [obj for obj in meshes if obj.name.endswith("_Helmet")]
    others = [obj for obj in meshes if obj is not helmet]
    draft = "draft" in sys.argv
    outfit_skin.bake(f"{name}_{head}", [helmet], 512 if draft else 1024, 4 if draft else 12, beside=others)
    for obj in others:
        bpy.data.objects.remove(obj)
    helmet.name = helmet.data.name = f"SKM_{name}_Helmet{head}"
    export(ART / "Characters" / f"{helmet.name}.fbx", [rig, helmet])
    shade(material, True, f"T_{name}_{head}")
    save(ART / "Characters" / f"{name}_{head}.blend")


def thin(source, mesh, name, share):
    """Collapse edges for a distant level. Skinning and dyes follow the surface."""
    obj = source.copy()
    obj.data = mesh.copy()
    obj.name = obj.data.name = name
    bpy.context.collection.objects.link(obj)
    modifier = obj.modifiers.new("Distance", "DECIMATE")
    modifier.ratio = share
    modifier.use_collapse_triangulate = True
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_move_to_index(modifier=modifier.name, index=0)
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
    bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
    return obj


def build_distance(name):
    if factions.skinned(name):
        return thin_outfit(name)
    clear()
    rig, meshes = assemble(name, bpy.data.materials.new("MI_Field"), reduced=True)
    for obj in meshes:
        export(ART / "Characters" / "LOD1" / (obj.name + ".fbx"), [rig, obj])
        near, stem = obj.data, obj.name.removesuffix("_LOD1")
        obj.name = near.name = "Source"
        for level, share in FAR.items():
            far = thin(obj, near, f"{stem}_LOD{level}", share)
            export(ART / "Characters" / f"LOD{level}" / (far.name + ".fbx"), [rig, far])
            print(far.name, len(far.data.polygons), "triangles", flush=True)
            bpy.data.objects.remove(far)


def thin_outfit(name):
    """Baked outfits thin the near mesh at every level, so one texture set fits all."""
    bpy.ops.wm.open_mainfile(filepath=str(ART / "Characters" / (name + ".blend")), load_ui=False)
    rig = next(ob for ob in bpy.context.scene.objects if ob.type == 'ARMATURE')
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
    for source in [ob for ob in rig.children if ob.type == 'MESH']:
        stem = source.name
        near = source.data
        source.name = near.name = "Source"
        for level, share in ((1, NEAR), *((k, NEAR * v) for k, v in FAR.items())):
            far = thin(source, near, f"{stem}_LOD{level}", share)
            export(ART / "Characters" / f"LOD{level}" / (far.name + ".fbx"), [rig, far])
            print(far.name, len(far.data.polygons), "triangles", flush=True)
            bpy.data.objects.remove(far)


if __name__ == "__main__":
    chosen = [name for name in OUTFITS if name in sys.argv] or OUTFITS
    if "distance" not in sys.argv:
        single = "characters" in sys.argv or chosen is not OUTFITS
        for asset in chosen if single else (*GUNS, *OUTFITS):
            build(asset)
    for asset in chosen:
        if "distance" not in sys.argv:
            for head in factions.HEADS.get(asset, ()):
                build_head(asset, head)
        for stem in (asset, *(f"{asset}_{head}" for head in factions.HEADS.get(asset, ()))):
            build_distance(stem) if stem == asset else thin_outfit(stem)
