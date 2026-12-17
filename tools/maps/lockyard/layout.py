"""Weir Street. +X toward defence, +Y toward the works. Ground level is Z=0."""

from . import architecture, quay
from .kit import Kit, PALETTE


def banks(k):
    # Split the foundation around the millrace. The water has no collision.
    k.block("Market", -5500, -1800, 5500, 1950, 250, "cobble", -250)
    k.block("Court", -5500, 1950, 5500, 3400, 250, "gravel", -250)
    k.block("WestQuay", -5500, -3100, -650, -1800, 250, "concrete", -250)
    k.block("EastQuay", 250, -3100, 5500, -1800, 250, "concrete", -250)
    k.box("Channel", 0, -3550, -125, 16000, 900, 10, "water")
    k.box("Race", -200, -2450, -125, 900, 1300, 10, "water")
    k.box("FarBank", 0, -4800, -125, 16000, 1600, 250, "concrete")
    k.box("Field", 0, 0, -330, 30000, 30000, 40, "grass")

    # Visible retaining walls close the playable perimeter.
    k.block("WestWall", -5600, -3100, -5500, 3400, 370, "brick_dark")
    k.block("EastWall", 5500, -3100, 5600, 3400, 370, "brick")
    for x1, x2 in ((-5500, -3500), (-1370, -240), (2230, 3120), (5270, 5500)):
        k.block("Boundary", x1, 3400, x2, 3500, 340, "brick_dark")
    for x1, x2 in ((-4210, -650), (250, 4180)):
        k.block("QuayWall", x1, -3100, x2, -3050, 112, "limestone")
        k.box("Coping", (x1 + x2) / 2, -3075, 109, x2 - x1, 56, 9, "concrete")
    for x in (-675, 275):
        for y1, y2 in ((-3050, -2704), (-2296, -1800)):
            k.block("Pier", x - 25, y1, x + 25, y2, 112, "limestone")
        quay.lamp(k, x, -2740, 112)
        quay.bollard(k, x, -2050, 112)
    k.block("RaceEnd", -650, -1800, 250, -1750, 112, "limestone")
    k.block("Bridge", -650, -2710, 250, -2290, 30, "timber", -30)
    for y in (-2710, -2290):
        k.box("Rail", -200, y, 53, 900, 12, 106, "iron", solid=True)
    quay.bridge(k, -200, -2500, 900, 420)
    quay.gates(k, -200, -2930, 900, -120)
    quay.wheel(k, -200, -4000, -120)
    quay.towpath(k, -200, -4000)
    for x1, x2 in ((-2220, -710), (310, 2960)):
        k.box("Drainage", (x1 + x2) / 2, -3015, 0, x2 - x1, 38, 1, "slate")
        for x in range(x1 + 8, x2, 45):
            k.box("Curb", x, -2975, 0, 43, 35, 2, "limestone")
    for x in (-720, 320):
        for y in range(-2660, -2300, 50):
            k.box("Threshold", x, y, 0, 136, 47, 2, "limestone")


def streets(k):
    # Distant roofs and trees fill the mill lane beyond the playable area.
    k.box("TreeLine", 0, -6350, -55, 13400, 1500, 110, "grass")
    for x in (-4450, -3270, -900, -610, 700, 1100, 2450, 3780, 4210):
        quay.tree(k, x, -5480, 0)
    # Bounds are intentional lane edges. The north row sits beyond the canal.
    buildings = [
        ("OldMill", -1050, -5000, 650, -4000, 960, "+y", "mill"),
        ("Bakery", -3100, -5010, -1560, -4100, 650, "+y", "house"),
        ("Granary", 1260, -5240, 3610, -4000, 780, "+y", "house"),
        ("Brewhouse", -5300, -5290, -3260, -4020, 820, "+y", "factory"),
        ("Chandlery", 3950, -5030, 5960, -4110, 525, "+y", "shed"),
        ("WestRow", -3670, -2100, -2190, -530, 625, "+y", "house"),
        ("EastRow", 2050, -2080, 3540, -480, 695, "+y", "house"),
        ("WeighHouse", -680, -1750, 620, -660, 540, "+y", "house"),
        ("Tannery", -3570, 620, -1780, 2110, 435, "-y", "shed"),
        ("ChapelRow", -970, 765, 450, 1760, 645, "-y", "house"),
        ("Stores", 2320, 550, 3840, 2010, 410, "-y", "shed"),
        ("Kiln", -240, 3400, 2230, 4680, 1080, "-y", "factory"),
        ("Foundry", -3500, 3400, -1370, 4540, 480, "-y", "shed"),
        ("Looms", 3120, 3400, 5270, 4480, 580, "-y", "house"),
        ("WestGate", -4520, -590, -3880, 540, 415, "-x", "shed"),
        ("EastGate", 3890, -450, 4510, 720, 390, "+x", "shed"),
        ("IceStore", -5500, -3100, -4210, -1750, 590, "+y", "house"),
        ("MaltStore", 4180, -3100, 5500, -1850, 410, "+y", "shed"),
        ("Laundry", -5500, 1980, -4320, 3400, 660, "-y", "house"),
        ("Cooperage", 4420, 1690, 5500, 3400, 610, "-y", "house"),
    ]
    for seed, (name, x1, y1, x2, y2, height, face, style) in enumerate(buildings):
        architecture.building(k, name, (x1 + x2) / 2, (y1 + y2) / 2,
                              x2 - x1, y2 - y1, height, face, style, seed)
    for x, y in ((-3210, -4200), (-1300, -4170), (875, -4210), (1040, -4630),
                 (2620, 3690), (-900, 3720)):
        quay.tree(k, x, y, 0)


def passage(k, name, x, y, side):
    """Through-room with offset openings, open shutters and a square-facing window."""
    for sign in (-1, 1):
        cy = y + sign * 478
        door = x + sign * 140
        for start, end in ((x - 470, door - 120), (door + 120, x + 470)):
            k.block(name, start, cy - 22, end, cy + 22, 355, "brick")
        k.block("Lintel", door - 120, cy - 22, door + 120, cy + 22, 105, "limestone", 250)
        for u in (-127, 127):
            k.box("DoorFrame", door + u, cy, 125, 14, 53, 250, "oak")
        k.box("OpenLeaf", door - sign * 234, cy - sign * 27, 122, 200, 8, 244, "teal")
        k.box("Strap", door - sign * 234, cy - sign * 32, 178, 191, 3, 10, "iron")
        k.box("Joist", x, y + sign * 235, 332, 890, 20, 32, "timber")
    k.box(name, x - side * 448, y, 177.5, 44, 912, 355, "plaster", solid=True)
    sx = x + side * 448
    for v in (-296, 296):
        k.box(name, sx, y + v, 177.5, 44, 320, 355, "brick", solid=True)
        k.box("Shutter", sx + side * 26, y + v, 175, 8, 245, 153, "teal")
    k.box("Sill", sx, y, 49, 48, 272, 98, "limestone", solid=True)
    k.box("Header", sx, y, 302.5, 48, 272, 105, "limestone", solid=True)
    k.box("Roof", x, y, 375, 974, 1034, 40, "slate", solid=True)
    k.box("Skylight", x, y, 411, 490, 260, 32, "glass")
    k.box("Pendant", x, y, 336, 160, 28, 12, "lamp")


def steps(k, name, x, y, width, dx, dy):
    """Six 20 cm risers, 45 cm treads, starting just outside the high edge."""
    for i in range(6):
        h = 120 - 20 * i
        offset = (i + .5) * 45
        k.box(name, x + dx * offset, y + dy * offset, h / 2,
              45 if dx else width, 45 if dy else width, h, "limestone", solid=True)


def works(k):
    k.block("LoadingDock", -350, 2250, 1450, 3400, 120, "concrete")
    steps(k, "BarrelSteps", -350, 2590, 540, -1, 0)
    steps(k, "HoistSteps", 1450, 2810, 480, 1, 0)
    steps(k, "ClerkSteps", 430, 2250, 490, 0, -1)
    # Optional 68 + 52 cm step-up. A sprint jump can also cut the corner
    # directly from the first crate onto the loading platform.
    k.block("HopUp", -960, 3010, -400, 3290, 68, "oak")
    k.block("Hopper", -172, 2920, 110, 3270, 220, "timber", 120)
    k.block("Hood", -345, 2830, 1445, 3400, 26, "zinc", 513)
    for x in (-190, 1320):
        k.box("CanopyPost", x, 2950, 316.5, 36, 36, 393, "iron", solid=True)
        k.box("CanopyBrace", x, 3080, 442, 24, 284, 18, "iron", (0, 0, -29))
    k.box("Gantry", 550, 2945, 492, 1790, 42, 42, "iron")


def cover(k):
    # Staggered screens let runners commit before the first long view opens.
    for name, x1, y1, x2, y2 in (
        ("Ward", 620, -1220, 1220, -965),
        ("WestReturn", -3070, -530, -2730, 175),
        ("BakeWall", -2080, -145, -1780, 620),
        ("EastReturn", 2660, -200, 2920, 550),
        ("BellWall", 2050, -480, 2290, 235),
        ("Winch", -2770, -3050, -2280, -2510),
        ("Keeper", -1290, -2580, -850, -2000),
        ("Spillway", 3010, -3050, 3490, -2470),
        ("Crane", 2050, -2640, 2420, -2080),
        ("Yarn", -2570, 2110, -2020, 2800),
        ("Coal", -1600, 2480, -1170, 3400),
        ("Wool", 2870, 2010, 3380, 2810),
        ("Lime", 2100, 2450, 2520, 3400),
    ):
        k.block(name, x1, y1, x2, y2, 275, "brick_dark")
        k.block("Cap", x1 - 4, y1 - 4, x2 + 4, y2 + 4, 17, "limestone", 275)
    k.block("Pump", -360, -195, 40, 210, 235, "limestone")
    k.box("PumpBase", -160, 7, 37, 415, 420, 74, "concrete")
    k.cylinder("Finial", -160, 7, 323, 96, 96, 176, "copper")
    k.sphere("Globe", -160, 7, 406, 125, 125, 137, "ochre")
    # Optional sprint vault into square from either team.
    k.block("WestSkip", -1780, 140, -1280, 224, 70, "concrete")
    k.block("EastSkip", 1280, -306, 1790, -222, 70, "concrete")
    for x, y, z, w, d, h in (
        (-4100, 1250, 0, 310, 190, 125), (4350, -1260, 0, 270, 230, 160),
        (-1770, -2910, 0, 205, 190, 130), (1030, -2280, 0, 285, 290, 197),
        (-955, -590, 0, 244, 205, 116), (850, 335, 0, 200, 235, 132),
        (1040, 2540, 120, 330, 280, 186), (-1030, 2210, 0, 240, 222, 110),
    ):
        k.box("Cargo", x, y, z + h / 2, w, d, h, "timber", solid=True)
        quay.crate(k, x, y, z + h / 2, w, d, h)


def site(k, letter, x, y, z, colour):
    """Low-profile enamel markings. The geometry is visible from both approaches."""
    for side in (-1, 1):
        k.box("Site", x + side * 161, y, z + 1, 10, 308, 1, colour)
        k.box("Site", x, y + side * 159, z + 1, 332, 10, 1, colour)
    glyph = {"A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
             "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110")}
    # An enamel site plate on the cargo remains legible from street level.
    cx, cy, cz = (1030, -2280, 106) if letter == "A" else (1040, 2540, 221)
    half_width = 142.5 if letter == "A" else 165
    for side in (-1, 1):
        k.box("Site", cx + side * (half_width + 6), cy, cz, 5, 91, 112, colour)
    for j, row in enumerate(glyph[letter]):
        for i, pixel in enumerate(row):
            if pixel == "1":
                k.box("Site", x + (i - 2) * 29, y + (j - 3) * 29, z + 1,
                      29, 29, 1, colour)
                for side in (-1, 1):
                    k.box("Site", cx + side * (half_width + 9), cy - side * (i - 2) * 12,
                          cz - (j - 3) * 12, 1, 12, 12, "ivory")


def scene():
    k = Kit()
    banks(k)
    streets(k)
    passage(k, "Customs", -1410, -1500, 1)
    passage(k, "Office", 1390, 1350, -1)
    works(k)
    cover(k)
    points = {"A": [625, -2675, 0], "Mid": [300, 0, 0], "B": [475, 2700, 120]}
    site(k, "A", *points["A"], "red")
    site(k, "B", *points["B"], "ochre")
    starts = []
    for side, sign, yaw in (("Attack", -1, 0), ("Defense", 1, 180)):
        for i, y in enumerate((0, -175, 175, -350, 350), 1):
            starts.append(dict(name=f"{side}{i}", position=[sign * 5000, y, 100], yaw=yaw))
    return dict(parts=k.parts, starts=starts, points=points, materials=PALETTE,
                callouts={"West Row": [-2900, -1360], "East Row": [2790, -1300],
                          "Customs": [-1410, -1380], "Office": [1390, 1350],
                          "Tannery": [-2650, 1430], "Stores": [3100, 1310],
                          "Old Mill": [-200, -3680], "Kiln": [820, 3720],
                          "Chapel": [-260, 1300], "Bridge": [-200, -2480]})
