"""Author original Field impact tiles and a UE 5.9 deferred decal. See docs/impacts.md."""

import math
import os
from pathlib import Path
import random
import struct


def tile(index):
    """Broken aggregate, splintered grain, rolled burrs, loose earth and a neutral chip."""
    rng = random.Random(9203 + index)
    stone, wood, metal, earth = index < 4, 4 <= index < 7, 7 <= index < 10, 10 <= index < 13
    phase = rng.uniform(-math.pi, math.pi)
    rays = [(phase + i * 2.4 + rng.uniform(-.3, .3), rng.uniform(.47, .83))
            for i in range(8 if stone else 5)]
    cracks = [(math.cos(a), math.sin(a), length) for a, length in rays]
    chips = []
    for _ in range(105 if earth else 44):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(.26, .79)
        chips.append((math.cos(a)*r, math.sin(a)*r, rng.uniform(.009, .041), rng.uniform(-1, 1)))
    pixels = bytearray()
    for j in range(128):
        y = (j - 63.5) / 64
        nearby = [c for c in chips if abs(y - c[1]) < c[2]]
        for i in range(128):
            x = (i - 63.5) / 64
            a = math.atan2(y, x)
            r = math.hypot(x, y)
            grit = rng.uniform(-1, 1)
            grain = math.sin(109*y + 2*math.cos(13*y) + math.sin(5*x))
            noise = (.043*math.sin(5*a + phase) + .036*math.sin(9*a - phase)
                     + .031*math.cos(17*a) + .018*math.sin(31*a + phase) + .025*grit)
            d = r - noise * (.36 if metal else .6 if earth else 1)
            light = (.8*x + .6*y) / max(.01, r)
            value, alpha = 52 + 14*grit, max(0, .77 - r) * (.93 + .25*grit)
            tint = (1, .77, .52) if wood else (1, .84, .64) if earth else (.88, .95, 1) if metal else (1, .97, .91)
            if wood:
                # Thin splits run with the fibres and end at staggered lengths.
                length = .39 + .24*grain + .12*math.sin(y*53 + phase + x*3)
                if abs(x) < length and abs(y) < .31 - .32*abs(x) + noise:
                    value, alpha = 142 + 46*grain + 32*grit, min(.94, (length - abs(x))*5)
            elif not earth:
                for dx, dy, length in cracks:
                    along = dx*x + dy*y
                    if not .2 < along < length:
                        continue
                    edge = dx*y - dy*x + .026*math.sin(along*29 + phase) + .009*grit
                    if abs(edge) < (.07 if stone else .034)*(length - along):
                        value, alpha = (38 if edge > -.007 else 211), .89
            for cx, cy, size, shade in nearby:
                dx, dy = x - cx, y - cy
                edge = math.hypot(dx + shade*dy, dy*(1.3 + .5*shade)) / size
                if edge < 1 + .26*grit:
                    value, alpha = 118 + 79*shade + grit*35, .76 - .28*edge
            if earth:
                d += .047*math.sin(21*x + phase)*math.sin(18*y) + .058*grit
                if d < .51:
                    value, alpha = 108 + 47*light + 46*grit, min(.84, (.56 - d)*3.1)
                if d < .275:
                    value, alpha = 55 + 23*grit + 24*light, .91
            elif metal:
                if d < .31:
                    value, alpha = 95 + 62*light + 17*grit, .94
                if d < .235:
                    value, alpha = 190 - 63*light + 22*grit, .99
            elif d < (.38 if stone else .26):
                value, alpha = 145 + 53*light + 26*grit + 19*math.sin(a*8), .94
            if d < (.245 if stone else .19):
                value, alpha = 64 - 34*light + 21*grit, .98
            if r - .34*noise < (.17 if stone else .115 if earth else .148):
                value, alpha = 13 + 8*grit + 31*r, 1.
            pixels.extend(max(0, min(255, round(value*t))) for t in reversed(tint))
            pixels.append(round(255*alpha))
    return pixels


def atlas(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream:
        stream.write(struct.pack("<BBB9xHHBB", 0, 0, 2, 512, 512, 32, 0x28))
        for row in range(4):
            tiles = [tile(row*4 + col) for col in range(4)]
            for y in range(128):
                for data in tiles:
                    stream.write(data[y*512:(y+1)*512])


def author():
    import unreal as ue

    root = "/Game/ProMod/Weapons/Field/Impacts"
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    source = project / "Saved/Impacts/T_FieldImpacts.tga"
    tools = ue.AssetToolsHelpers.get_asset_tools()
    graph = ue.MaterialEditingLibrary
    editor = ue.get_editor_subsystem(ue.EditorAssetSubsystem)
    if editor.list_assets(root, True, False):
        raise RuntimeError("Only generate into an empty impact folder")
    atlas(source)
    ue.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.Enable 0")
    task = ue.AssetImportTask()
    task.filename = str(source)
    task.destination_path = root
    task.automated = True
    task.factory = ue.TextureFactory()
    task.save = False
    tools.import_asset_tasks([task])
    texture, = task.get_objects()
    data = texture.get_editor_property("asset_import_data")
    relative = os.path.relpath(source, project / "Content" / root.removeprefix("/Game/"))
    data.scripted_add_filename(Path(relative).as_posix(), 0, "")
    texture.set_editor_property("compression_settings", ue.TextureCompressionSettings.TC_BC7)
    texture.set_editor_property("srgb", True)

    mat = tools.create_asset("M_FieldImpacts", root, ue.Material, ue.MaterialFactoryNew())
    mat.set_editor_property("blend_mode", ue.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("material_domain", ue.MaterialDomain.MD_DEFERRED_DECAL)

    def node(kind, x, y, **settings):
        result = graph.create_material_expression(mat, getattr(ue, "MaterialExpression" + kind), x, y)
        for key, value in settings.items():
            result.set_editor_property(key, value)
        return result

    def wire(src, dst, pin="", out=""):
        if not graph.connect_material_expressions(src, out, dst, pin):
            raise RuntimeError(f"Cannot connect {src} {out} to {dst} {pin}")

    uv = node("TextureCoordinate", -1540, -420, u_tiling=.25, v_tiling=.25)
    color = node("DecalColor", -1740, -220)
    offset = node("ComponentMask", -1520, -200, r=True, g=True, b=False, a=False)
    wire(color, offset, out="RGB")
    add = node("Add", -1280, -350)
    wire(uv, add, "A")
    wire(offset, add, "B")
    sample = node("TextureSample", -1000, -350, texture=texture)
    wire(add, sample, "UVs")
    fade = node("Multiply", -630, -80)
    wire(sample, fade, "A", "A")
    wire(node("DecalLifetimeOpacity", -990, 10), fade, "B")

    # Reject back faces and perpendicular surfaces crossing the projection volume.
    normal = node("SceneTexture", -1750, 250, scene_texture_id=ue.SceneTextureId.PPI_WORLD_NORMAL)
    rgb = node("ComponentMask", -1470, 250, r=True, g=True, b=True, a=False)
    wire(normal, rgb)
    dot = node("DotProduct", -1200, 300)
    wire(rgb, dot, "A")
    wire(node("ObjectOrientation", -1470, 440), dot, "B")
    facing = node("Multiply", -980, 300, const_b=-2.5)
    wire(dot, facing, "A")
    bias = node("Add", -760, 300, const_b=-1.25)
    wire(facing, bias, "A")
    mask = node("Saturate", -560, 300)
    wire(bias, mask)
    opacity = node("Multiply", -310, 80)
    wire(fade, opacity, "A")
    wire(mask, opacity, "B")
    prop = ue.MaterialProperty
    if not (graph.connect_material_property(sample, "RGB", prop.MP_BASE_COLOR)
            and graph.connect_material_property(opacity, "", prop.MP_OPACITY)):
        raise RuntimeError("Unable to wire impact outputs")
    graph.recompile_material(mat)
    if not editor.save_loaded_assets([texture, mat], False):
        raise RuntimeError("Unable to save impact packages")


if __name__ == "__main__":
    author()
