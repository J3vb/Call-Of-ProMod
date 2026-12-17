"""Original lock furniture and waterside planting, in centimetres.

All pieces dress solid level geometry or occupy the inaccessible mill race.
The layout owns collision, including the bridge parapets and cargo cores.
"""

from math import atan2, cos, degrees, hypot, pi, sin, tan, tau
from random import Random


def wheel(kit, x, y, water_z):
    """Undershot wheel on the +Y face of the mill, with 25 cm of paddle immersion."""
    z = water_z + 215
    along_y = (0, 0, 90)
    kit.box("Bearing", x, y + 6, z, 102, 14, 102, "limestone")
    kit.cylinder("Axle", x, y + 80, z, 35, 35, 162, "iron", along_y)
    # Tangential chords meet at their outside corners. The oak blades span
    # the space between the two iron rims, with a slight forward scoop.
    segments = 24
    chord = 2 * 217 * tan(pi / segments)
    for offset in (30, 132):
        kit.cylinder("WheelBoss", x, y + offset, z, 76, 76, 23, "teal", along_y)
        for i in range(segments):
            a = tau * i / segments
            u, v = cos(a), sin(a)
            kit.box("Rim", x + 206 * u, y + offset, z + 206 * v,
                    chord, 15 + i % 2, 22, "iron", (degrees(a) + 90, 0, 0))
            if i % 2 == 0:
                kit.box("Spoke", x + 113 * u, y + offset, z + 113 * v,
                        180, 13, 17, "teal", (degrees(a), 0, 0))
    # Metal band and bolt heads on the exposed end of the shaft.
    for i in range(segments):
        a = tau * i / segments
        u, v = cos(a), sin(a)
        kit.box("RimBand", x + 206 * u, y + 140, z + 206 * v,
                chord - 2, 2 + i % 2, 9, "copper", (degrees(a) + 90, 0, 0))
        kit.box("Paddle", x + 216 * u, y + 81, z + 216 * v,
                49, 90, 6, "oak", (degrees(a) + 11, 0, 0))
        if i % 2 == 0:
            kit.cylinder("RimPin", x + 206 * u, y + 141, z + 206 * v,
                         9, 9, 5, "copper", along_y)
            kit.cylinder("Stud", x + 29 * u, y + 145, z + 29 * v,
                         6, 6, 5, "iron", along_y)
    kit.cylinder("AxleCollar", x, y + 148, z, 48, 48, 9, "copper", along_y)


def bridge(kit, x, y, w, d):
    """Plate girders with triangular reinforcement over a flush east-west deck."""
    bays = max(2, round(w / 125))
    pitch = w / bays
    angle = degrees(atan2(78, pitch))
    for side in (-1, 1):
        edge = y + side * d / 2
        kit.box("Girder", x, edge, -15.5, w, 24, 32, "iron")
        for z, material in ((5, "iron"), (101.5, "teal")):
            kit.box("Flange", x, edge, z, w, 21, 10, material)
        for i in range(bays + 1):
            u = x - w / 2 + i * pitch
            kit.box("Rib", u, edge, 53, 10, 18, 88, "teal")
            for z in (14, 92):
                kit.cylinder("Rivet", u, edge, z, 6, 6, 21, "zinc", (0, 0, 90))
            if i < bays:
                tilt = angle if i % 2 else -angle
                kit.box("Truss", u + pitch / 2, edge, 53, hypot(pitch, 78), 16, 8,
                        "teal", (tilt, 0, 0))
        kit.box("DeckJoint", x + side * (w / 2 - 7), y, 0, 14, d - 22, 1, "iron")


def _reeds(kit, x, y, water_z):
    rng = Random(round(x * 13 + y))
    for i in range(11):
        a = rng.uniform(0, tau)
        h = rng.uniform(38, 84)
        u, v = x + rng.uniform(-18, 18), y + rng.uniform(-10, 10)
        if i < 3:
            kit.cylinder("Reed", u, v, water_z + 43, 1.8, 1.8, 92, "grass")
            kit.cylinder("Cattail", u, v, water_z + 94, 4, 4, 16, "timber")
        else:
            kit.box("Rush", u, v, water_z + h * 0.37, 5, 1.5, h,
                    "leaf" if i % 2 else "grass", (rng.uniform(8, 43), degrees(a), 0))


def gates(kit, x, y, width, water_z):
    """A pair of mitre gates. The hinge line spans X and the point faces -Y."""
    reach = width * 0.13
    length = hypot(width / 2, reach)
    depth = 45 - water_z
    for side in (-1, 1):
        u = x + side * width / 4
        v = y - reach / 2
        yaw = side * degrees(atan2(reach, width / 2))
        kit.box("GateLeaf", u, v, (78 - depth) / 2, length, 26, 78 + depth,
                "oak", (0, yaw, 0))
        for z in (70, -3, water_z + 16):
            kit.box("GateStrap", u, v, z, length, 34, 15, "iron", (0, yaw, 0))
        tilt = side * degrees(atan2(54 - water_z, length))
        kit.box("GateBrace", u, v, (86 + water_z) / 2, hypot(length, 54 - water_z),
                30, 14, "teal", (tilt, yaw, 0))
        post = x + side * width / 2
        kit.box("Quoin", post, y, (92 - depth) / 2, 58, 60, 92 + depth, "limestone")
        kit.cylinder("Pintle", post, y, 96, 40, 40, 12, "iron")
        kit.cylinder("Pivot", post, y, 109, 16, 16, 22, "teal")
        _reeds(kit, post - side * 32, y + 48, water_z)
    kit.box("Mitre", x, y - reach, (82 - depth) / 2, 28, 38, depth + 82, "timber")
    # Enamel gauge on the downstream face, with alternating major/minor ticks.
    kit.box("Gauge", x, y - reach + 20, water_z / 2, 16, 3, 120 - water_z, "ivory")
    for i in range(0, int(54 - water_z), 10):
        tick = 13 if i % 50 == 0 else 7
        kit.box("Graduation", x + tick / 2 - 7, y - reach + 22, 50 - i,
                tick, 2, 3, "red" if i % 50 == 0 else "iron")


def crate(kit, x, y, z, w, d, h):
    """Dress a timber box centred at (x, y, z) with cleats and export labels."""
    for side in (-1, 1):
        kit.box("Cleat", x, y, z + side * (h / 2 - 5.5), w + 5, d + 5, 10, "oak")
        kit.box("Hoop", x + side * w * 0.37, y, z, 4, d + 6, h + 1, "iron")
        for end in (-1, 1):
            kit.box("Upright", x + side * (w / 2 - 4), y + end * (d / 2 - 4),
                    z, 12, 12, h - 18, "oak")
        for span, yaw, u, v in ((w, 0, x, y + side * d / 2), (d, 90, x + side * w / 2, y)):
            tilt = side * degrees(atan2(h - 20, span - 20))
            kit.box("Brace", u, v, z, hypot(span - 20, h - 20), 3, 10,
                    "oak", (tilt, yaw, 0))
        kit.box("Waybill", x - side * w / 4, y + side * d / 2, z + h / 5,
                21, 1, 14, "ivory")
        kit.box("Seal", x - side * w / 4, y + side * (d / 2 + 0.5), z + h / 5 + 3,
                16, 0.7, 3, "red")


def lamp(kit, x, y, z):
    """Cast post with a four-pane lantern and copper crown."""
    for elevation, diameter, height, material in (
        (4, 30, 8, "iron"), (31, 20, 46, "iron"), (55, 24, 5, "teal"),
        (166, 9, 222, "iron"), (271, 14, 6, "copper"), (279, 22, 6, "iron"),
    ):
        kit.cylinder("LampPost", x, y, z + elevation, diameter, diameter, height, material)
    kit.box("Housing", x, y, z + 284, 32, 32, 6, "iron")
    kit.box("Lantern", x, y, z + 307, 26, 26, 40, "lamp")
    for u in (-13, 13):
        for v in (-13, 13):
            kit.box("Mullion", x + u, y + v, z + 307, 3, 3, 40, "iron")
    kit.box("Crown", x, y, z + 330, 38, 38, 6, "iron")
    kit.box("Hood", x, y, z + 337, 25, 25, 8, "teal")
    kit.sphere("Finial", x, y, z + 346, 12, 12, 12, "copper")


def bollard(kit, x, y, z):
    for elevation, diameter, height, material in (
        (3, 40, 6, "iron"), (22, 23, 32, "iron"), (31, 24, 6, "ochre"), (42, 38, 8, "iron")
    ):
        kit.cylinder("Bollard", x, y, z + elevation, diameter, diameter, height, material)


def tree(kit, x, y, z):
    """Fastigiate poplar for the towpath beyond the play boundary."""
    rng = Random(round(17 * x + 31 * y))
    height = rng.uniform(730, 980)
    kit.cylinder("Trunk", x, y, z + height * 0.32, 37, 37, height * 0.64, "timber")
    kit.sphere("Canopy", x, y, z + height * 0.61, 190, 185, height * 0.72, "moss")
    # Stagger secondary sprays around the trunk. Narrow the crown at its tip.
    for i in range(27):
        t = i / 26
        angle = i * 2.4 + rng.uniform(-0.2, 0.2)
        r = rng.uniform(54, 80) * (1 - 0.55 * t)
        size = rng.uniform(65, 136) * (1 - 0.28 * t)
        kit.sphere("Spray", x + cos(angle) * r, y + sin(angle) * r,
                   z + height * (0.36 + 0.51 * t), size, size, size * 2,
                   "moss" if i % 3 == 0 else "leaf", (-16, degrees(angle), 0))


def towpath(kit, x, y):
    """Dress the far side of the lock. All distances are relative to the axle."""
    for side in (-1, 1):
        # Mooring stones, iron rings, algae and waterline scuffing.
        for i in range(6):
            u = x + side * (320 + 104 * i)
            kit.box("Towpath", u, y + 9, -18, 102, 22, 36, "limestone")
            kit.box("Waterline", u, y + 5, -112, 103, 13, 16 + 6 * (i % 3), "moss")
            if i % 2:
                kit.box("Fender", u, y + 25, -81, 31, 26, 157, "timber")
                kit.box("Shoe", u, y + 25, -14, 33, 28, 12, "iron")
        # Paired drains follow the darker brick pilasters.
        u = x + side * 802
        kit.cylinder("Drain", u, y + 18, 450, 15, 15, 942, "copper")
        for z in range(42, 945, 150):
            kit.cylinder("Collar", u, y + 18, z, 21, 21, 8, "iron")
        _reeds(kit, x + side * 325, y + 64, -120)
        kit.box("SluiceFrame", x + side * 395, y + 6, 105, 94, 15, 210, "limestone")
        kit.box("Sluice", x + side * 395, y + 15, 98, 76, 8, 196, "timber")
        for z in (42, 162):
            kit.box("Tie", x + side * 395, y + 21, z, 84, 6, 8, "iron")
    # Railings on the banks beyond the wheel separate the houses from the water.
    for left, length in ((-3070, 1890), (820, 2700)):
        for z in (37, 96):
            kit.box("Fence", left + length / 2, y + 3, z, length, 5, 6, "iron")
        for u in range(left, left + length + 1, 90):
            kit.box("FencePost", u, y + 3, 51, 6, 6, 102, "teal")
