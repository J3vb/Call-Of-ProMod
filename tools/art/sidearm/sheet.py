"""Typeset the original Cycles plates. Requires Pillow and system fonts."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent
DOC = HERE.parents[2] / "docs" / "art" / "Sidearm"
INK, STEEL, PAPER, GOLD = "#172329", "#49585d", "#e7e8e4", "#feb260"
RULE = "#afb7b7"
board = Image.new("RGB", (2560, 1984), PAPER)
draw = ImageDraw.Draw(board)


def label(x, y, string, size=28, fill=INK, font='consolab', anchor="lm"):
    face = ImageFont.truetype(font + ".ttf", size)
    draw.text((x, y), string, fill=fill, font=face, anchor=anchor)


def still(name, center, width, original=False, shadow=False):
    folder = DOC if original else HERE / "proof"
    with Image.open(folder / (name + ".png")) as raw:
        layer = raw.convert("RGBA")
    if name not in ("FirstPerson", "Sight"):
        x0, y0, x1, y1 = layer.getbbox()
        assert min(x0, y0, layer.width-x1, layer.height-y1) >= 1, f"Clipped view {name}"
    layer = layer.resize((width, round(width * layer.height / layer.width)), Image.Resampling.LANCZOS)
    x, y = center[0] - width // 2, center[1] - layer.height // 2
    if shadow:
        mask = Image.new("L", board.size)
        mask.paste(layer.getchannel("A"), (x+12, y+34))
        mask = mask.filter(ImageFilter.GaussianBlur(30)).point(lambda v: v * .26)
        board.paste(INK, (0, 0, *board.size), mask)
    board.paste(layer, (x, y), layer)


def caption(x, y, index, name):
    draw.rectangle((x, y-16, x+48, y+16), INK)
    label(x+24, y, index, 22, GOLD, anchor="mm")
    label(x+64, y, name, 25)


def compose():
    draw.rectangle((0, 0, 2559, 167), INK)
    for x in (65, 98):
        draw.polygon(((x, 121), (x+26, 121), (x+58, 46), (x+32, 46)), GOLD)
    label(190, 75, "HARRIER", 111, PAPER, 'seguibl')
    label(802, 64, "HEAVY SIDEARM", 33, GOLD)
    label(802, 111, "SECONDARY SLOT   /   MODERN", 25, PAPER, "consola")
    label(2492, 64, "CALL OF PROMOD", 36, PAPER, "bahnschrift", "rm")
    label(2492, 110, "FIELD COLLECTION    /    WEAPON STUDY", 24, GOLD, anchor="rm")

    gradient = Image.linear_gradient("L").resize((1540, 1160))
    board.paste(Image.composite(Image.new("RGB", gradient.size, "#a9b5b9"),
                                Image.new("RGB", gradient.size, "#dce0dd"), gradient), (0, 168))
    for x in range(72, 1520, 140):
        for y in range(288, 1250, 140):
            draw.line((x-5, y, x+5, y), '#98a7aa', 2)
            draw.line((x, y-5, x, y+5), '#98a7aa', 2)
    still("Hero", (792, 754), 1412, True, True)
    caption(64, 224, "01", "FRONT QUARTER")
    label(66, 1196, "FIELD HARDWARE", 24)
    label(66, 1237, "STEEL  /  SAND  /  RUBBER  /  BRASS", 24, STEEL)
    for i, c in enumerate(("#455362", "#9d8666", "#282b2a", "#c4914c")):
        draw.rectangle((66+i*70, 1272, 126+i*70, 1285), c)

    draw.rectangle((1540, 168, 2559, 1328), "#d4d9d8")
    for i, name in enumerate(("FirstPerson", "Sight")):
        offset = 562*i
        caption(1602, 208+offset, ("02", "03")[i], ("READY", "SIGHT PICTURE")[i])
        label(2498, 208+offset, "70° HORIZONTAL", 24, STEEL, anchor="rm")
        still(name, (2050, 490+offset), 896, True)
    draw.line((0, 1328, 2560, 1328), RULE, 2)
    for i, (name, x, w, render_width) in enumerate((
            ("Left", 0, 744, 690), ("Right", 744, 744, 690),
            ("Rear", 1488, 340, 262), ("Quarter", 1828, 732, 611))):
        if i:
            draw.line((x, 1366, x, 1890), RULE, 2)
        caption(x+44, 1380, f"0{i+4}", "REAR QUARTER" if name == "Quarter" else name.upper())
        still(name, (x+w//2, 1662), render_width)
    draw.rectangle((0, 1932, 2559, 1983), INK)
    label(54, 1958, "LOD 0    /    13,636 TRIANGLES    /    1 SECTION    /    7 BONES", 23, PAPER)
    label(2504, 1958, "BLENDER    /    CYCLES     +     FIELD PBR", 23, GOLD, anchor="rm")
    board.save(DOC / "Harrier.png")


if __name__ == "__main__":
    compose()
