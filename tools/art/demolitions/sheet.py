"""Typeset the six original Cycles views with Pillow and local Windows fonts."""

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from field_source import DOCS, WORK

INK, WARM, WHITE = "#172128", "#ffba62", "#f7f5eb"
WIDTH = 2400


def font(size, weight=600, width=92):
    face = ImageFont.truetype("bahnschrift.ttf", size)
    face.set_variation_by_axes([weight, width])
    return face


def plate():
    sheet = Image.new("RGB", (WIDTH, 2112), INK)
    draw = ImageDraw.Draw(sheet)

    def label(x, y, copy, size=34, color=WHITE, align="lt", weight=600, width=92):
        draw.text((x, y), copy, font=font(size, weight, width), fill=color, anchor=align)

    def silhouette(name, cx, cy, width, height, shadow=0):
        obj = Image.open(WORK / (name + ".png")).convert("RGBA")
        obj = ImageOps.contain(obj.crop(obj.getbbox()), (width, height), Image.Resampling.LANCZOS)
        x, y = cx - obj.width // 2, cy - obj.height // 2
        if shadow:
            mask = Image.new("L", sheet.size)
            mask.paste(obj.getchannel("A"), (x+10, y+shadow))
            mask = mask.filter(ImageFilter.GaussianBlur(shadow)).point(lambda c: c * .56)
            sheet.paste("#060f19", (0, 0, *sheet.size), mask)
        sheet.paste(obj, (x, y), obj)

    # Offset a soft pool of cool light behind the warm leading edge.
    wash = Image.radial_gradient("L").resize((3040, 1740)).crop((240, 273, 2640, 1193))
    sheet.paste(ImageOps.colorize(wash, "#748993", "#101920"), (0, 0))
    draw.line((84, 106, 2316, 106), "#91a0a5", 2)
    for x in (86, 107):
        draw.polygon([(x, 76), (x+15, 47), (x+29, 47), (x+14, 76)], WARM)
    label(157, 48, "CALL OF PROMOD     /     FIELD COLLECTION", 34)
    label(2316, 48, "WEAPON STUDY     03", 34, WHITE, "rt")
    label(77, 146, "OSPREY", 204, WHITE, width=82, weight=700)
    label(90, 328, "DEMOLITIONS     /     PUMP SHOTGUN", 40, WARM)
    silhouette("Hero", 1200, 514, 2210, 700, 37)
    tris, bones, slots = map(int, (WORK / "stats.txt").read_text(encoding="ascii").split())
    stats = f"{tris:,} TRIANGLES      /      {bones} BONES      /      {slots} MATERIAL"
    label(2314, 832, stats + ("S" if slots != 1 else ""), 31, WHITE, "rt")
    draw.rectangle((0, 920, WIDTH, 1299), fill="#d2d7d4")
    for x in (1088, 1312):
        draw.line((x, 957, x, 1264), "#9da8a9", 2)
    for name, cx, w in (("Left", 559, 972), ("Rear", 1200, 140), ("Right", 1841, 972)):
        label(cx, 958, name.upper(), 31, INK, "mt")
        silhouette(name, cx, 1137, w, 242)

    for name, copy, x in (("FirstPerson", "FIRST PERSON", 72), ("Sight", "AIMED VIEW", 1212)):
        label(x, 1341, copy, 35, WARM)
        frame = Image.open(DOCS / (name + ".png"))
        sheet.paste(frame.resize((1116, 628), Image.Resampling.LANCZOS), (x, 1401))
    label(72, 2059, "FIELD MODERN    /    BLENDER CAMERA STUDY", 28, "#bbc5c7")
    label(2328, 2059, "HORIZONTAL FOV    70°", 28, "#bbc5c7", "rt")
    sheet.save(DOCS / "Osprey.png")


if __name__ == "__main__":
    plate()
