"""Lay out the full-size Cycles passes as a Field review sheet with Pillow."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PASSES = HERE / "__pycache__" / "proofs"
DOCS = HERE.parents[2] / "docs" / "art" / "AlderScope"
INK = "#101b25"
GOLD = "#ffba62"
PAPER = "#e7ebe9"
PALE = "#b0c1c8"


def plate():
    sheet = Image.new("RGB", (2400, 3520), INK)
    pen = ImageDraw.Draw(sheet)

    def label(x, y, text, size=34, color=PAPER, font="consolab.ttf", align="la"):
        pen.text((x, y), text, color, font=ImageFont.truetype(font, size), anchor=align)

    def backdrop(y, height, bottom, top):
        field = Image.linear_gradient("L").resize((2400, height))
        sheet.paste(Image.composite(Image.new("RGB", field.size, bottom),
                                    Image.new("RGB", field.size, top), field), (0, y))

    def put(name, x, y, w):
        with Image.open(PASSES / (name + ".png")) as im:
            if im.width < w:
                raise ValueError(f"{name} needs a full-resolution render")
            panel = im.convert("RGBA").resize((w, round(w * im.height / im.width)), Image.Resampling.LANCZOS)
            sheet.paste(panel, (x, y), panel)

    # The cast and finish studies share a cool-to-warm studio palette.
    backdrop(0, 951, "#354653", "#0c141c")
    label(85, 51, "CALL OF PROMOD     /     FIELD COLLECTION", 34, GOLD)
    label(78, 89, "ALDER   /   SCOPE", 111, PAPER, "segoeuib.ttf")
    label(2315, 65, "OPTIONAL OPTIC    /    BLENDER STUDY", 34, GOLD, align="ra")
    label(2315, 132, "2,372 TRIANGLES     +     1 OPAQUE SECTION", 32, PALE, align="ra")
    pen.line((85, 261, 2315, 261), "#73848f", 2)
    pen.line((85, 261, 304, 261), GOLD, 5)
    put("hero", 5, 259, 1600)
    pen.line((1650, 332, 1650, 880), "#63747e", 2)
    put("rear", 1707, 288, 565)
    label(85, 850, "01   /   FRONT THREE-QUARTER", 33)
    label(2295, 850, "02   /   REAR", 33, align="ra")
    backdrop(951, 470, "#a9b5b9", "#dae0de")
    for x, name, title in ((60, "left", "03   /   LEFT"), (1230, "right", "04   /   RIGHT")):
        label(x+25, 986, title, 33, INK)
        put(name, x, 1031, 1110)
    pen.line((1200, 1020, 1200, 1350), "#87989e", 2)
    backdrop(1421, 603, "#233340", "#111b23")
    label(85, 1463, "05   /   ALDER", 33, GOLD)
    label(2315, 1463, "ORIGINAL OPEN SIGHTS RETAINED", 33, PALE, align="ra")
    put("full", 115, 1441, 2170)
    backdrop(2024, 755, "#314651", "#657581")
    pen.line((1200, 2095, 1200, 2720), "#94a3aa", 2)
    for x, name, title in ((45, "FieldHeritage", "06   /   HERITAGE"), (1240, "FieldModern", "07   /   MODERN")):
        put(name, x, 2024, 1095)
        label(x + 1070, 2085, title, 32, PAPER, align="ra")
    pen.rectangle((0, 2779, 2400, 3520), INK)
    label(85, 2811, "08   /   FIRST PERSON", 34, GOLD)
    label(1230, 2811, "09   /   ADS", 34, GOLD)
    label(2315, 2811, "BLENDER CAMERA PREVIEW", 31, PALE, align="ra")
    put("ready", 85, 2883, 1085)
    put("ads", 1230, 2883, 1085)
    sheet.save(DOCS / "AlderScope.png")


if __name__ == "__main__":
    DOCS.mkdir(exist_ok=True, parents=True)
    plate()
    for view in ("ready", "ads"):
        with Image.open(PASSES / (view + ".png")) as render:
            image = render.convert("RGB")
            image.info.clear()
            image.save(DOCS / ("Alder" + ("ADS" if view == "ads" else "Ready") + ".png"))
