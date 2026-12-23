"""Bake local north-up radar plates from the same collision kit as the levels.

Run with Python and Pillow after editing either study. Units here are Blender
metres. Keep the centre/extent in sync with UI/FieldRadar.h (UE mirrors X).
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE/"Crash"), str(HERE/"Wawa")]
import district
import geometry
import cover
import town
import yard
import verify


def bake(name, kit, center, size, perimeter, width):
    scale = width / size[0] * 4
    image = Image.new("RGB", (4*width, round(size[1]*scale)), "#101b22")
    pen = ImageDraw.Draw(image)

    def project(x, y):
        return (round((size[0]/2+x-center[0])*scale),
                round((size[1]/2-y+center[1])*scale))

    outline = [project(x, y) for x, y in perimeter]
    pen.polygon(outline, "#485b62")
    for i in range(1, 16):
        u = image.width*i//16
        v = image.height*i//16
        pen.line((u, 0, u, image.height), "#35494f", width=2)
        pen.line((0, v, image.width, v), "#35494f", width=2)

    floors, blocks = [], []
    for index, x, y, z, w, d, h, angle in verify.boxes(kit):
        key = kit.layout[index][0]
        group = kit.parts[key]["group"]
        if key in ("Roads", "Parcels", "Kerbs", "Court") or group in ("Planting", "Furniture", "Litter"):
            continue
        shape = [project(*verify.transform(x, y, angle, dx*w, dy*d))
                 for dx, dy in ((-1,-1), (1,-1), (1,1), (-1,1))]
        if group == "Buildings" and z < .25 and w*d > 2:
            floors.append(shape)
        elif z-h < 1.65 and z+h > .46:
            if group == "Wreckage":
                color = "#deba81"
            elif group in ("Street", "Cover"):
                color = "#9ba9a5"
            elif group == "Buildings" and w*d > 5:
                color = "#1b2b32"
            else:
                color = "#c4d2cc"
            blocks.append((shape, color))
    for shape in floors:
        pen.polygon(shape, "#25363e")
    for shape, color in blocks:
        pen.line(shape + shape[:1], "#13232b", width=9)
        pen.polygon(shape, color)
        pen.line(shape + shape[:1], color, width=4)
    pen.line(outline + outline[:1], "#c3d6d2", width=9)
    image = image.resize((width, image.height//4), Image.Resampling.LANCZOS)
    image.save(HERE.parents[1]/"CallOfProMod"/"Resources"/"FrontEnd"/f"Radar{name}.png")


def training():
    # Schematic of the static Training walls, four raised corners, ramps
    # and centre platform measured in the template. Ignore movable targets.
    kit = geometry.Kit()
    kit.group = "Cover"
    kit.asset("Platforms")
    for angle in (0, 90, 180, 270):
        x, y = verify.transform(0, 0, angle, 15, 15)
        kit.collider((x,y,1), (6,6,2))
        for side in (-10, 10):
            x, y = verify.transform(0, 0, angle, 16.5, side)
            kit.collider((x,y,1), (3,4,2),angle)
        x, y = verify.transform(0, 0, angle, 7, 0)
        kit.collider((x,y,1), (4,4,2),angle)
    kit.group = "Buildings"
    kit.asset("Hub")
    kit.collider((0,0,1),(10,10,2))
    for angle in (0, 90, 180, 270):
        x, y = verify.transform(0, 0, angle, 17.6, 0)
        kit.collider((x,y,1),(2.5,5,2),angle)
    return kit


if __name__ == "__main__":
    bake("Training", training(), (0, 0), (42, 42),
         [(-18,-18), (18,-18), (18,18), (-18,18)], 384)
    bake("Crash", district.build(), (9, -4), (144, 81),
         [town.xy(*p) for p in town.EDGE], 640)
    arena = geometry.Kit()
    yard.build(arena)
    arena.group = "Cover"
    cover.build(arena)
    bake("Wawa", arena, (0, 0), (32, 32),
         [(-12.4,-13.46), (12.41,-13.46), (12.41,13.6), (-12.4,13.6)], 384)
