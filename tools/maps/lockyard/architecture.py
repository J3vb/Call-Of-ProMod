"""Street fronts in centimetres. The whole sealed building has one blocking hull."""

from dataclasses import dataclass, replace
from math import atan2, cos, degrees, hypot, pi, sin, sqrt


@dataclass(frozen=True)
class Front:
    """Local X runs along the facade and local +Y faces out into the street."""

    kit: object
    name: str
    x: float
    y: float
    width: float
    depth: float
    eave: float
    nx: int
    ny: int

    def part(self, u, v, z, w, d, h, mat, *, pitch=0, roll=0, round_section=False):
        primitive = self.kit.cylinder if round_section else self.kit.box
        primitive(self.name, self.x + u * self.ny + v * self.nx,
                  self.y - u * self.nx + v * self.ny, z, w, d, h, mat,
                  rotation=(pitch, degrees(atan2(-self.nx, self.ny)), roll))

    def panel(self, u, z, w, h, mat, relief, pitch=0):
        """Set the exposed face at relief cm, with 1 cm embedded in masonry."""
        self.part(u, (self.depth + relief - 1) / 2, z, w, relief + 1, h, mat, pitch=pitch)


def window(f, u, sill, w, h, frame="ivory", arched=False):
    """Divided lights with a stone sill and an optional radial brick arch."""
    r = w / 2 if arched else 0
    spring = sill + h - r
    f.panel(u, (spring + sill) / 2, w + 16, h - r + 12, frame, 4)
    f.panel(u, (spring + sill) / 2, w, h - r, "glass", 5)
    f.panel(u, sill - 6, w + 34, 12, "limestone", 11)
    f.panel(u, sill + (h - r) * .63, w, 6, frame, 7)
    if not arched:
        f.panel(u, sill + h / 2, 6, h, frame, 8)
        return
    f.part(u, f.depth / 2 + 2, spring, w, w, 7, "glass", roll=90, round_section=True)
    for i in range(11):
        a = pi * (i + .5) / 11
        stone = "limestone" if i in (0, 5, 10) else "brick_pale"
        f.panel(u + (r + 6) * cos(a), spring + (r + 6) * sin(a),
                pi * (r + 6) / 11, 20 if i != 5 else 28, stone, 9, degrees(a) + 90)
    for offset in (-r / 2, 0, r / 2):
        height = h - r + sqrt(r * r - offset * offset)
        f.panel(u + offset, sill + height / 2, 5, height, frame, 8)
    f.panel(u, spring, w, 6, frame, 7.5)


def door(f, u, width, height, paint):
    """Closed leaf with transom, hanging strap and raised stiles."""
    f.panel(u, height / 2 + 5, width + 24, height + 10, "limestone", 4)
    f.panel(u, height / 2, width, height, paint, 6)
    f.panel(u, height - 23, width - 18, 30, "glass", 8)
    f.panel(u, height + 10, width + 42, 16, "limestone", 10)
    for side in (-1, 1):
        f.panel(u + side * (width / 2 - 5), (height - 44) / 2, 10, height - 44, paint, 9)
    f.panel(u, 26, width - 12, 14, paint, 8)
    f.panel(u - width * .31, 98, 18, 5, "iron", 11)


def roof(f, material, wall, ridge, *, center=0, span=None):
    """Two pitched planes. Thick inward-facing sloped beams fill both gable ends."""
    w = span or f.width
    angle = atan2(ridge, w / 2)
    length = hypot(w / 2, ridge)
    thickness = ridge * cos(angle)
    for side in (-1, 1):
        pitch = -side * degrees(angle)
        f.part(center + side * (w / 4 - thickness * sin(angle) / 2), 0,
               f.eave + ridge / 2 - thickness * cos(angle) / 2,
               length, f.depth - 1 + .4 * side, thickness, wall, pitch=pitch)
        f.part(center + side * w / 4, 0, f.eave + ridge / 2 + 6,
               length + 9, f.depth + 42, 16, material, pitch=pitch)
    f.part(center, 0, f.eave + ridge + 12, 25, f.depth + 48, 14, material)


def _houses(f, wall, seed):
    # Repeated party walls make even a single large hull read as a terrace.
    units = max(1, round(f.width / 610))
    width = f.width / units
    tiers = max(1, round(f.eave / 320))
    for i in range(units):
        u = (i + .5) * width - f.width / 2
        tiles = ("tile", "slate", "slate")[(i + seed) % 3]
        rise = min(320, width * .41)
        roof(f, tiles, wall, rise, center=u, span=width)
        paint = ("teal", "timber", "iron")[(i + seed) % 3]
        door(f, u - width * .22, 104, 232, paint)
        for floor in range(tiers):
            sill = 78 + floor * f.eave / tiers
            window(f, u + width * .22, sill, 120, 157)
            if floor:
                window(f, u - width * .22, sill, 120, 157)
        if rise > 165:
            window(f, u, f.eave + 28, 72, 90, paint)
        f.panel(u - width / 2 + 14, f.eave / 2, 9, f.eave, "zinc", 12)
        chimney = u - width * .29
        f.part(chimney, 0, f.eave + rise * .57, 57, 80, rise + 80, "brick_dark")
        f.part(chimney, 0, f.eave + rise * 1.07 + 42, 70, 93, 12, "limestone")


def _mill(f, wall):
    """Reserve the bottom centre for the wheel and carry the hoist tower above it."""
    roof(f, "slate", wall, min(470, f.width * .35))
    bay = f.width / 5
    for i in range(-2, 3):
        for floor in range(3):
            if floor == 0 and abs(i) < 2:
                continue
            if floor == 0 and i == -2:
                door(f, i * bay, 202, 260, "teal")
            else:
                window(f, i * bay, 84 + floor * f.eave / 3, 154, 209, "iron", arched=True)
    for i in range(6):
        u = (i - 2.5) * bay + (18 if i == 0 else -18 if i == 5 else 0)
        base = 320 if i in (2, 3) else 0
        f.panel(u, (f.eave + base) / 2, 42, f.eave - base, "brick_dark", 8)
        for z in (44, 304, 624, f.eave - 18):
            if z > base:
                f.panel(u, z, 55, 24, "limestone", 12)
    for z in (310, 630, f.eave):
        f.panel(0, z, f.width, 16, "limestone", 6)

    # A stone race arch surrounds the bearing behind the wheel.
    for i in range(19):
        a = pi * (i + .5) / 19
        f.panel(254 * cos(a), 95 + 254 * sin(a), 41, 32 if i != 9 else 44,
                "limestone" if i % 2 else "brick_pale", 11, degrees(a) + 90)
    for side in (-1, 1):
        f.panel(side * 254, 48, 34, 96, "limestone", 11)

    # Stepped Flemish gable and a clock large enough to read across the lock.
    top = f.eave + 286
    f.part(0, f.depth / 2 - 215, f.eave + 128, 502, 530, 316, wall)
    f.panel(0, f.eave - 28, 520, 20, "limestone", 62)
    f.panel(0, top - 4, 516, 8, "copper", 61)
    for side in (-1, 1):
        f.panel(side * 217, f.eave + 131, 46, 298, "brick_dark", 58)
        f.panel(side * 217, f.eave - 56, 38, 36, "limestone", 50)
        f.panel(side * 217, f.eave - 87, 30, 26, "limestone", 30)
    for i in range(5):
        width = 502 - 104 * i
        f.part(0, f.depth / 2 - 215, top + 25 + i * 58, width, 530, 50, wall)
        f.part(0, f.depth / 2 - 215, top + 54 + i * 58, width + 22, 548, 8, "limestone")
    z = f.eave + 148
    for r, depth, mat in ((127, 53, "limestone"), (116, 56, "copper"), (101, 59, "ivory")):
        f.part(0, f.depth / 2 + depth, z, 2 * r, 2 * r, 10, mat, roll=90, round_section=True)
    for i in range(12):
        a = pi * i / 6
        f.panel(87 * cos(a), z + 87 * sin(a), 16, 5, "iron", 66, degrees(a))
    for length, angle in ((55, 10), (80, -150)):
        a = angle * pi / 180
        f.panel(length * cos(a) / 2, z + length * sin(a) / 2, length, 8, "iron", 68, angle)
    f.part(0, f.depth / 2 + 68, z, 18, 18, 10, "copper", roll=90, round_section=True)


def _works(f, wall, shed):
    bays = max(1, round(f.width / 880))
    width = f.width / bays
    for i in range(bays):
        u = (i + .5) * width - f.width / 2
        roof(f, "zinc" if shed else "slate", wall, width * .24, center=u, span=width)
        if i == 0:
            door(f, u, min(332, width * .6), min(f.eave - 30, 317), "timber")
        else:
            for side in (-1, 1):
                window(f, u + width * .22 * side, 105, width * .27, 180, "iron")
        if f.eave >= 610:
            for side in (-1, 0, 1):
                window(f, u + width * .29 * side, f.eave - 231, width * .23, 164, "iron")
        f.panel(u, f.eave + 56, width * .19, 54, "iron", 6)
        f.panel(u - width / 2 + 20, f.eave / 2, 40, f.eave, wall, 10)
    if not shed:
        u, v = -f.width * .27, -f.depth * .19
        for z, dia, h, mat in ((330, 268, 680, "brick_dark"), (887, 213, 475, wall),
                               (1470, 176, 720, wall), (1822, 198, 35, "brick_dark"),
                               (1853, 186, 27, "limestone"), (1867, 147, 2, "iron")):
            f.part(u, v, z, dia, dia, h, mat, round_section=True)


def _secondary(f, style):
    """Service elevations. Fewer openings and simpler trim face the back alleys."""
    back = replace(f, nx=-f.nx, ny=-f.ny)
    if style == "house":
        for i in (-1, 0, 1):
            window(back, i * f.width / 3, f.eave - 208, 112, 142, "timber")
        back.panel(0, 280, f.width, 16, "limestone", 5)
        back.panel(0, 110, 142, 220, "timber", 6)
    else:
        for i in (-1, 1):
            window(back, i * f.width / 4, f.eave - 164, 146, 98, "iron")
    for sign in (-1, 1):
        side = replace(f, nx=f.ny * sign, ny=-f.nx * sign, width=f.depth, depth=f.width)
        if style == "house":
            window(side, 0, f.eave - 208, 105, 142, "timber")
            side.panel(0, 280, side.width, 16, "limestone", 5)
        elif style == "shed":
            side.panel(0, f.eave - 104, side.width * .64, 82, "iron", 4)
            side.panel(0, f.eave - 104, side.width * .62, 66, "glass", 5)
        else:
            for u in (-side.width / 4, side.width / 4):
                z = f.eave - 230
                side.part(u, side.depth / 2, z, 214, 214, 8, "limestone", roll=90, round_section=True)
                side.part(u, side.depth / 2, z, 192, 192, 10, "glass", roll=90, round_section=True)
                side.panel(u, z - 158, 214, 316, "limestone", 3)
                side.panel(u, z - 153, 192, 306, "glass", 6)
                side.panel(u, z - 106, 8, 400, "iron", 8)
                for crossbar in (z, z - 152):
                    side.panel(u, crossbar, 192, 8, "iron", 7)


def building(kit, name, x, y, w, d, h, face, style, seed=0):
    """Place a sealed block from world dimensions and choose its main street face."""
    nx, ny = {"+x": (1, 0), "-x": (-1, 0), "+y": (0, 1), "-y": (0, -1)}[face]
    f = Front(kit, name, x, y, d if nx else w, w if nx else d, h, nx, ny)
    wall = {"house": ("brick", "plaster", "brick_pale", "brick_dark")[seed % 4],
            "mill": "brick", "factory": "brick_dark", "shed": "brick_pale"}[style]
    kit.box(name, x, y, h / 2, w, d, h, wall, solid=True)
    f.part(0, 0, 22, f.width + 6, f.depth + 6, 44, "concrete")
    f.part(0, 0, h - 12, f.width + 16, f.depth + 16, 22, "limestone")
    if style == "mill":
        _mill(f, wall)
    elif style == "house":
        _houses(f, wall, seed)
    else:
        _works(f, wall, style == "shed")
    if style != "mill":
        _secondary(f, style)
