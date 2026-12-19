"""Foundry bays. Dimensions in centimetres, +Z up, front towards -Y."""
from math import atan2, degrees, dist

NOMINAL = {
    "Wall": (240, 30, 320), "Door": (240, 30, 320), "Window": (240, 30, 320),
    "Corner": (40, 40, 320), "Roof": (240, 240, 20), "Walk": (240, 120, 20),
    "Fence": (240, 30, 200), "Canopy": (240, 100, 60), "Service": (80, 30, 150)
}


class Part:
    def __init__(self, key, group, use):
        self.key = key
        self.group = group
        self.use = use
        self.solids = []
        self.boxes = []

    def box(self, finish, xyz, size, bevel=.35, tilt=(0, 0, 0)):
        self.solids.append((finish, xyz, size, bevel, tilt, 0))

    def stud(self, x, y, z, radius=1.6, finish="Zinc", depth=1.4, sides=8):
        self.solids.append((finish, (x, y, z), (radius, radius, depth), 0, (90, 0, 0), sides))

    def bar(self, finish, start, end, width, depth=None):
        x, y, z = (b-a for a, b in zip(start, end))
        pitch = -degrees(atan2(z, dist((0, 0), (x, y))))
        self.box(finish, tuple((a+b)/2 for a, b in zip(start, end)),
                 (dist(start, end), depth or width, width), min(.24, width/10),
                 (0, pitch, degrees(atan2(y, x))))

    def block(self, xyz, size):
        self.boxes.append(dict(center_cm=xyz, size_cm=size))


def bay(key):
    use = {"Wall": "Solid 240 cm infill with high ventilation grille",
           "Door": "Open portal with 140 x 230 cm clear passage",
           "Window": "Open counter with 90 cm sill and a louvred transom"}
    p = Part(key, "Bays", use[key])
    opening = key != "Wall"
    sill = key == "Window"
    # Both sides have the same finish. Returns and free ends can face the camera.
    for low, high, depth, finish in [(0, 16, 36, "Stone"), (16, 75, 30, "Dado"),
                                     (75, 79, 30, "Ocher"), (79, 86, 30, "Dado"),
                                     (86, 237, 30, "Lime"), (237, 298, 30, "Lime"),
                                     (298, 302, 34, "Stone"), (302, 314, 32, "Lime"),
                                     (314, 320, 38, "Stone")]:
        split = opening and high <= 237 and (not sill or high > 86)
        for x in (-98, 98) if split else (0,):
            p.box(finish, (x, 0, (low+high)/2), (44 if split else 240, depth, high-low), .48)
    if opening:
        for sign in (-1, 1):
            start = 86 if sill else 0
            p.box("Iron", (73*sign, 0, (start+230)/2), (6, 32, 230-start), .55)
            p.block((95*sign, 0, 115), (50, 32, 230))
            for side in (-1, 1):
                for h in (112, 214):
                    p.stud(73*sign, side*16.4, h, 1)
                if not sill:
                    p.box("Ocher", (73*sign, side*16.4, 38), (5, 1, 58))
                    for h in range(20, 66, 14):
                        p.box("Iron", (73*sign, side*17, h), (4.8, .4, 5), .1, (0, -26, 0))
        p.box("Iron", (0, 0, 233.5), (152, 32, 7))
        p.box("Stone", (0, 0, 241), (170, 38, 8), .7)
        lintel = 206 if sill else 230
        p.block((0, 0, (320+lintel)/2), (140, 32, 320-lintel))
    else:
        p.block((0, 0, 160), (240, 32, 320))
    if sill:
        p.box("Stone", (0, 0, 88), (162, 46, 4))
        p.block((0, 0, 45), (140, 40, 90))
        p.box("Iron", (0, 0, 208), (140, 14, 4))
        for z in range(212, 230, 5):
            p.box("Zinc", (0, 0, z), (140, 12, 1), .2, (24, 0, 0))
        for x in (-46, 0, 46):
            p.box("Iron", (x, 0, 220), (3, 15, 20))
        for side in (-1, 1):
            for x in (-96, 96):
                p.box("Iron", (x, side*15, 163), (32, 3, 141))
                for z in range(97, 234, 9):
                    p.box("Dado", (x, side*17.5, z), (27, 4, 8), .3, (side*12, 0, 0))
                for z in (96, 162, 230):
                    p.box("Ocher", (x, side*20.4, z), (31, 1.4, 3))
    if key == "Wall":
        for side in (-1, 1):
            p.box("Iron", (0, side*15.8, 262), (142, 2, 33))
            for z in range(250, 278, 5):
                p.box("Zinc", (0, side*17.8, z), (136, 1.6, 3), .16, (-side*30, 0, 0))
            for x in (-68, -23, 23, 68):
                p.box("Iron", (x, side*18, 262), (3, 2, 32))
    return p


def pier():
    p = Part("Corner", "Bays", "Four-way joint, end cap or freestanding pier")
    for low, high, finish in [(0, 18, "Stone"), (18, 75, "Dado"), (75, 79, "Ocher"),
                              (79, 86, "Dado"), (86, 284, "Stone"), (284, 295, "Ocher"),
                              (295, 314, "Iron"), (314, 320, "Stone")]:
        p.box(finish, (0, 0, (low+high)/2), (40, 40, high-low), .55)
    for x in (-16, 16):
        for y in (-16, 16):
            p.box("Iron", (x, y, 156), (9, 9, 221))
            for z in (54, 158, 258):
                p.stud(x, 1.3*y, z, 1.6)
    p.block((0, 0, 160), (40, 40, 320))
    return p


def fence():
    p = Part("Fence", "Street", "Open pickets, one solid movement barrier across the bay")
    for x in (-112, 112):
        p.box("Stone", (x, 0, 9), (16, 28, 18), 1)
        p.box("Iron", (x, 0, 107), (9, 10, 178))
        p.box("Ocher", (x, 0, 183), (10, 11, 12))
        p.box("Zinc", (x, 0, 198), (10, 11, 4))
    for z in (24, 155, 181):
        p.box("Iron", (0, 0, z), (215, 6, 5))
    for x in range(-100, 101, 10):
        p.box("Iron", (x, 0, 102), (2, 3, 188), .18)
    for side in (-1, 1):
        p.bar("Zinc", (-106, side*3.5, 26), (106, side*3.5, 153), 3.5, 1)
        for x in (-105, 105):
            for z in (24, 155, 181):
                p.stud(x, side*3.4, z)
    p.block((0, 0, 100), (240, 12, 200))
    return p


def walk():
    p = Part("Walk", "Street", "Kerbed 120 cm pavement strip with a drain grate")
    p.box("Stone", (0, 0, 6), (240, 120, 12), .6)
    for i, x in enumerate((-90, -30, 30, 90)):
        for y in (-14, 35):
            if x == 90 and y == -14:
                for edge in (64.5, 115.5):
                    p.box("Stone", (edge, -14, 16), (8.6, 48.6, 8))
                for edge in (-32.8, 4.8):
                    p.box("Stone", (x, edge, 16), (42, 11, 8))
            else:
                p.box("Stone", (x, y, 16), (59.6, 48.6, 8), .47)
        p.box("Ocher" if i % 2 else "Iron", (x, -50, 15), (59.8, 20, 10), .55)
    p.box("Iron", (90, -14, 17), (42, 26, 1), .2)
    for x in range(71, 111, 3):
        p.box("Zinc", (x, -14, 18.75), (1.3, 26.6, 2.5), .18)
    p.block((0, 0, 10), (240, 120, 20))
    return p


def roof():
    p = Part("Roof", "Bays", "Stackable square cap with raised standing seams")
    p.box("Stone", (0, 0, 5), (240, 240, 10), .65)
    p.box("Iron", (0, 0, 12), (240, 240, 4))
    for x in range(-100, 101, 40):
        p.box("Zinc", (x, 0, 16), (39.5, 240, 4))
        p.box("Iron", (x-18, 0, 19), (1.5, 240, 2))
    p.block((0, 0, 10), (240, 240, 20))
    return p


def canopy():
    p = Part("Canopy", "Fixtures", "Cantilever rain hood, rear edge against wall")
    for x in (-96, 96):
        p.box("Iron", (x, 47, 28), (10, 6, 56))
        p.bar("Iron", (x, 44, 4), (x, -38, 34), 5)
        p.bar("Iron", (x, 44, 50), (x, -45, 35), 5)
        for z in (7, 48):
            p.stud(x, 43.8, z)
    for x in range(-110, 111, 20):
        p.box("Ocher" if abs(x) != 90 else "Lime", (x, 0, 47),
              (19.9, 98, 3), .28, (9.5, 0, 0))
        p.bar("Iron", (x-9, -47, 41), (x-9, 47, 56.75), 1.6)
    p.box("Iron", (0, -46, 34), (240, 6, 12))
    p.box("Ocher", (0, -49.5, 36), (240, 1, 6))
    p.box("Zinc", (0, 47, 57), (240, 6, 6))
    p.block((0, 0, 44), (240, 100, 28))
    return p


def service():
    p = Part("Service", "Fixtures", "Relay cabinet 24 with conduit, dial and knife switch")
    for x in (-24, -12, 12):
        p.box("Zinc", (x, 9, 28), (3.4, 4, 56))
        for z in (10, 46):
            p.box("Iron", (x, 9, z), (6, 6, 4))
    p.box("Iron", (0, 3, 101), (72, 18, 94), .9)
    p.box("Dado", (0, -7, 101), (68, 3, 89), .6)
    p.box("Zinc", (0, 0, 149), (78, 24, 2))
    for z in (60, 142):
        p.box("Iron", (0, 13.5, z), (70, 3, 7))
    for h in range(65, 81, 4):
        p.box("Iron", (0, -9, h), (50, 2, 2), .2, (24, 0, 0))
    for r, y, finish in [(11, -9, "Iron"), (9, -10.5, "Zinc"), (7, -11, "Lime")]:
        p.stud(-16, y, 102, r, finish, 2, 20)
    p.bar("Iron", (-18, -12, 100), (-13, -12, 106), 1)
    p.box("Iron", (18, -10, 102), (12, 4, 21))
    p.box("Ocher", (18, -13, 104), (10, 4, 8), .7)
    p.box("Ocher", (0, -9, 129), (60, 2, 22))
    # Raised machine number drawn as disconnected segments.
    for z in (122, 129, 136):
        p.box("Iron", (-7, -10.2, z), (10, 1, 2), .1)
    for x, z in ((-3, 132.5), (-11, 125.5), (4, 133)):
        p.box("Iron", (x, -10.2, z), (2, 1, 5), .1)
    p.box("Iron", (11, -10.2, 129), (2, 1, 16), .1)
    p.box("Iron", (6, -10.2, 129), (6, 1, 2), .1)
    for x in (-30, 30):
        for z in (61, 141):
            p.stud(x, -9, z, 1)
    p.block((0, 0, 101), (72, 24, 94))
    return p


def parts():
    return [bay(k) for k in ("Wall", "Door", "Window")] + [
        pier(), roof(), walk(), fence(), canopy(), service()]
