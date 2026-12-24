"""Save the set as one Blender file. Every model is marked as an asset and stands on a row per group."""
import bpy

import village


def save(sc, g, meta, place, path):
    for obj in list(sc.collection.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)
    y = 0
    for group in dict.fromkeys(m["group"] for m in meta.values()):
        folder = bpy.data.collections.new(village.PREFIX+group)
        sc.collection.children.link(folder)
        x = deep = 0
        for key, m in meta.items():
            if m["group"] != group:
                continue
            obj = place(key)
            sc.collection.objects.unlink(obj)
            folder.objects.link(obj)
            size = [b-a for a, b in zip(m["lo"], m["hi"])]
            if x > 90:
                x, y, deep = 0, y+deep+3, 0
            obj.location = (x-m["lo"][0], y-m["lo"][1], 0)
            x += size[0]+2
            deep = max(deep, size[1])
            obj.asset_mark()
            obj.asset_data.tags.new("Sluisdorp")
            obj.asset_data.tags.new(group)
        y += deep+6
    for image in bpy.data.images:
        if image.source == "FILE":
            image.pack()
            name = "//Textures/"+image.name
            image.filepath_raw = "/"*1023
            image.filepath_raw = name
            for entry in image.packed_files:
                entry.filepath = "/"*1023
                entry.filepath = name
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    space.params.directory = b"/"*767
                    space.params.directory = b"//"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=False)
