"""Pack a portable Blender review scene with both operators and live attachments."""

from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preview import MOVE, load_pair, pair_stage


def track(rig, clips):
    animation = rig.animation_data_create()
    animation.action = None
    layer = animation.nla_tracks.new()
    layer.name = "Field review"
    for start, action, reverse in clips:
        strip = layer.strips.new(action, start, bpy.data.actions["AN_" + action])
        strip.use_reverse = reverse
        strip.extrapolation = 'HOLD'


def mount(body, gun, placement):
    # Blender parents to the tail. Bring the weapon origin back to the head
    # and remove the orientation of the socket in the bind pose.
    body.matrix_world = placement
    socket = body.data.bones["weapon_r"]
    rest = socket.matrix_local
    gun.parent, gun.parent_type, gun.parent_bone = body, 'BONE', socket.name
    gun.matrix_parent_inverse = Matrix.Identity(4)
    gun.matrix_basis = MOVE((0, -socket.length, 0)) @ rest.inverted() @ MOVE(rest.translation)

    body.name = body.data.name.removeprefix("SK_")
    gun.name = gun.data.name.removeprefix("SK_")


def equip(body, gun, placement):
    mount(body, gun, placement)
    rifle = gun.name
    reload_clip = "Reload" + rifle
    if rifle == "Alder":
        clips = [(16, "Field_ADS", False), (51, "Field_ADS", True)]
        reload_start = 68
    else:
        clips = [(16, "Field_ADS", True), (92, "Field_ADS", False)]
        reload_start = 32
    track(body, sorted(clips + [(reload_start, "Field_" + reload_clip, False)]))
    track(gun, [(reload_start, rifle + "_" + reload_clip, False)])


def localize():
    # Appending records absolute source filenames even on local data.
    # A standalone review copy needs no links back to a build machine.
    sources = [block for block in bpy.data.user_map() if block.library_weak_reference]
    for block in sources:
        name = block.name
        local = block.copy()
        block.user_remap(local)
        block.name = "Source"
        local.name = name
    bpy.data.batch_remove(ids=sources)


def pack_atlas():
    # Appending four files can create duplicate image datablocks.
    atlas = {}
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        for node in material.node_tree.nodes:
            if node.type != 'TEX_IMAGE':
                continue
            image = node.image
            name = Path(image.filepath).name
            if name not in atlas:
                content = Path(bpy.path.abspath(image.filepath)).read_bytes()
                image.filepath_raw = "//Materials/" + name
                image.pack(data=content, data_len=len(content))
                atlas[name] = image
            node.image = atlas[name]
    if len(atlas) != 3 or not all(image.packed_file for image in atlas.values()):
        raise RuntimeError("The complete Field atlas must be packed")


def review_stage():
    scene = pair_stage()
    # Leave the sweep for camera renders and keep the rear orbit clear.
    scene.objects["Cyclorama"].hide_set(True)
    scene.frame_end = 120
    for body, gun, placement in load_pair():
        equip(body, gun, placement)
    for frame, label in ((1, "Ready"), (16, "Swap aim"), (32, "Kestrel reload"),
                         (51, "Lower Alder"), (68, "Alder bolt"), (92, "Raise Kestrel")):
        scene.timeline_markers.new(label, frame=frame)
    scene.frame_set(1)
    return scene


def watch_stage():
    import rainshot
    from preview import append, pose, studio

    scene = rainshot.stage(studio)
    scene.frame_end = 90
    for body, gun, placement in rainshot.subjects(append):
        pose(body, gun, "Idle", 29, placement)
        mount(body, gun, placement)
    scene.timeline_markers.new("Watch", frame=29)
    scene.frame_set(29)
    return scene


def build_review(output, watch=False):
    if output.suffix != ".blend" or output.exists():
        raise ValueError("Choose a new .blend output path")
    scene = watch_stage() if watch else review_stage()
    localize()
    pack_atlas()
    for action in bpy.data.actions:
        action.use_fake_user = False
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'FILE_BROWSER' and space.params:
                    space.params.directory = b"//"
                if space.type == 'VIEW_3D':
                    space.overlay.show_overlays = False
                    space.shading.color_type = 'TEXTURE'
                    space.shading.background_type = 'VIEWPORT'
                    space.shading.background_color = (.12, .16, .19)
                    space.region_3d.view_perspective = 'CAMERA'
                    space.region_3d.view_camera_zoom = 11
                    space.region_3d.view_location = (0, 0, 132 if watch else 89)
                    space.region_3d.view_distance = 230
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.save_as_mainfile(filepath=str(output), relative_remap=False, compress=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    build_review(Path(args[0]).resolve(), "watch" in args[1:])
