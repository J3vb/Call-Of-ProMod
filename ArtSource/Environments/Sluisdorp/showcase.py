"""Small display scene for pictures of the set. This is not a map layout."""
from random import Random

HOUSES = (("StepGable", -3.7, 9.8, 0), ("Cafe", 6, 9.4, 0), ("RowBrick", -10.6, 9, 0), ("RowPlaster", -17, 9, 0), ("RowYellow", 15.2, 9.4, 0),
          ("Ruin", 24, 9.2, 0), ("LockHouse", -14, -20, 180), ("Church", 6, -33, 180), ("Farmhouse", 27, -21, 180), ("Mill", -34, -26, 160))


def assemble(place, g):
    import village as v
    from math import cos, radians, sin

    def put(name, x, y, yaw=0, z=0):
        keys = [k for k in g.parts if k == v.PREFIX+name or (k.startswith(v.PREFIX+name+"_") and k[len(v.PREFIX):] not in v.LOOSE)]
        assert keys, name
        a = radians(yaw)
        for k in keys:
            u, w, h = v.ASSEMBLY.get(k[len(v.PREFIX):], (0, 0, 0)) if len(keys) > 1 else (0, 0, 0)
            place(k, (x+u*cos(a)-w*sin(a), y+u*sin(a)+w*cos(a), z+h), yaw)

    def one(name, x, y, yaw=0, z=0):
        place(v.PREFIX+name, (x, y, z), yaw)
    for h in HOUSES:
        put(*h)
    r = Random(2)
    # Canal along X between y = -10 and y = -4.
    for i in range(-14, 14):
        x = i*4+2
        if i in (-4, -5):
            continue  # The lock head replaces two quays on both banks.
        one("Quay_Straight" if i != 3 else "Quay_Stairs", x, -4)
        one("Quay_Straight", x, -10, 180)
    for i in range(-7, 7):
        one("CanalWater", i*8+4, -7)
        one("CanalBed", i*8+4, -7)
        for y in (0, 8, 16, 24):
            one("Ground_Setts8m" if y < 8 else "Ground_Grass8m", i*8+4, y+.55)
        for y in (-14.5, -22.5, -30.5, -38.5, -46.5):
            one("Ground_Grass8m", i*8+4, y)
        for x in (0, 4):
            one("Pavement", i*8+x+2, 4.35)
    put("Lock", -16, -7, 90)
    one("DrawBridge", 0, -7)
    one("ArchBridge", 22, -7)
    one("Barge", 10.5, -8, 4, -1.3)
    one("RowBoat", 6.4, -5.1, -8, -1.3)
    for x in (4, 16, -6, -22):
        one("Bollard", x, -3.6)
    for x in range(-50, 54, 7):
        if abs(x+16) > 7 and abs(x) > 5 and abs(x-22) > 5:
            one("Tree_Poplar" if r.random() < .6 else "Tree_PoplarYoung", x, -11.8, r.uniform(0, 360))
    for x, y in ((30, -15), (36, -16), (12, -14)):
        one("Tree_PollardWillow", x, y, r.uniform(0, 360))
    one("VillagePump", 1.2, 1.3, 20)
    for x in (-8, 11, -20, 20):
        one("GasLamp", x, 2.8)
    one("Sandbags_Nest", 4.2, -2.3, 0)
    one("Sandbags_Wall2m", -4.2, -2.4, 6)
    one("Sandbags_Loose", -2.9, -1.7)
    one("Hedgehog", -6.8, -.9, 15)
    one("Hedgehog", 7.8, -1.4, 50)
    one("BarbedWire", 11, -1.9, 4)
    one("AmmoStack", 4.4, -3.4, 10)
    one("AmmoCrate", 2.9, -1.3, 60)
    one("FarmCart", -9.4, 1.4, 24)
    one("BurntLorry", 16.5, .2, 160)
    one("CafeTable", 8.3, 4.2, 0, .1)
    one("Chair", 8.9, 4.3, 90, .1)
    one("ChairFallen", 7.4, 3.8, 200, .1)
    one("BarrelStack", 10.2, 4.4, 0, .1)
    one("Bicycle", 3.0, 4.75, 3, .1)
    one("Bench", -6.4, 4.7, 0, .1)
    one("SignPost", -1.6, -3.2, 0)
    one("PosterColumn", -12.6, 1.6)
    one("Rubble_Bricks", 19.6, 3)
    one("Rubble_Small", 12.8, 3.6)
    one("Rubble_WallSlab", 21.6, 1.8, 25)
    one("HandCart", -15.5, 2.8, -10)
    one("MilkChurns", -8.4, 4.4, 0, .1)
    one("LeafLitter", -5, 1)
    one("LeafLitter", 6, 1.7, 80)
    for x, k in ((-3.5, "StoneWall"), (.5, "StoneWall"), (11.5, "StoneWall"), (15.5, "StoneWall")):
        one(k, x, -14.6)
    one("IronGate", 6, -14.6)
    for x in (5, 7):
        one("GatePillar", x, -14.6)
    for i in range(16):
        one(("Grave_Round", "Grave_Cross", "Grave_Leaning", "Grave_Tomb")[i % 4], -4+(i % 8)*2.7+(1.5 if i % 8 > 3 else -1), -17-2.6*(i//8), 180+r.uniform(-6, 6))
    for i in range(4):
        one("Hedge_4m", 21+i*4, -13.6)
    one("GardenWall_Dip", -22, -14)
    one("GardenWall", -26, -14)
    one("Bush", -16, -13.6)
    for i in range(12):
        one("Reeds", 26+i*1.3, -9.3, 0, -1.2)
    for _ in range(70):
        one("TallGrass", r.uniform(-40, 40), r.uniform(-44, -11.5), r.uniform(0, 360))
    for i in range(9):
        one("TelegraphPole", -30+i*9, 3.1)


VIEWS = {
    "Dorp": ((-13.2, -1.6, 1.75), (3, 7.2, 3.2), 23),
    "Kanaal": ((2.2, -4.6, 1.7), (17, -9.2, .5), 22),
    "Sluis": ((-24.5, -4.0, 2.2), (-10.5, -9.4, .6), 24),
    "Kerkhof": ((-10.5, -13.2, 1.9), (5, -27, 6.4), 20),
    "Boven": ((-26, -38, 27), (3, -1, 0), 27),
}


def render(names, place, camera, floor, sc, shots, g):
    import bpy
    assemble(place, g)
    for name in VIEWS if names == "all" else names.split(","):
        camera(*VIEWS[name])
        sc.render.filepath = str(shots/f"Sfeer_{name}.jpg")
        bpy.ops.render.render(write_still=True)
