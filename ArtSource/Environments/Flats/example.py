"""Two test arrangements that prove the pieces fit. Not maps, only a check on the grid."""
from random import Random

BAYS, DEEP, FLOORS, Z0 = 6, 4, 4, .15


def block():
    rng = Random(90); out = []
    def add(name, x, y, z=0, yaw=0): out.append((name, (x, y, z), yaw))
    top = lambda i: 2 if i == 5 else 3 if i == 4 else FLOORS   # east end has come down
    south = ["WallBalcony", "WallWindow", "WallDoor", "WallBalcony", "WallWindowTeal", "WallWindowSmashed"]
    variety = ["WallWindow", "WallWindowSmashed", "WallWindowOpen", "WallWindowTeal", "WallWindowBoarded", "WallWindow"]
    for f in range(FLOORS):
        z = Z0+f*3
        for i in range(BAYS):
            x = 1.5+i*3
            if f < top(i):
                s = "WallDoor" if (f, i) == (0, 2) else "WallStair" if i == 2 else "WallBalcony" if i in (0, 3) else rng.choice(variety)
                if (f, i) == (1, 4): s = "WallBreach"
                if (f, i) in ((1, 5), (2, 4)): s = "WallCollapsed"
                add(s, x, 0, z)
                if i in (0, 3) and f: add(rng.choice(("Balcony", "BalconyBars", "BalconyGlazed")) if f < 3 else "BalconyBroken", x, 0, z)
                add("WallStair" if i == 2 else rng.choice(variety) if (f, i) != (1, 5) else "WallBreach", x, 12, z, 180)
            for j in range(DEEP):
                y = 1.5+j*3
                stair = i == 2 and j > 1
                if f < top(i) and not (stair and f):
                    floor = "Floor" if i == 2 else ("FloorTile" if (i, j) in ((1, 3), (4, 3)) else rng.choice(("FloorLino", "FloorParquet")))
                    if (f, i, j) == (1, 4, 0): floor = "FloorHole"
                    if f == 1 and i == 5: floor = "FloorEdge"
                    add(floor, x, y, z, 90 if floor == "FloorEdge" else 0)
                if f == top(i) and i < 4 or f == FLOORS-1 and i < 4:
                    if f == FLOORS-1 and not stair: add("RoofSlab", x, y, z+3)
        for j in range(DEEP):
            y = 1.5+j*3
            add("WallPlain" if j in (0, 3) else rng.choice(variety), 0, y, z, -90)
            if f < 2: add("WallBreach" if (f, j) == (1, 1) else "WallCollapsed" if f == 1 and j == 2 else "WallPlain", 18, y, z, 90) if f == 0 else None
            if f == FLOORS-1: add("RoomWallBreach" if j == 1 else "RoomWall", 12, y, z, 90)
            door = j == 1
            if f < 4: add("HallDoorOpen" if door else "HallWall", 6, y, z, 90)
            add(("HallDoor" if f == 1 else "HallDoorOpen") if door else "HallWall", 9, y, z, -90)
        for i in (0, 1, 3, 4):
            if f < top(i): add("RoomWallDoor" if i in (1, 3) else "RoomWallBreach" if (f, i) == (0, 4) else "RoomWall", 1.5+i*3, 6, z)
        for j in (2, 3):
            if f < 3: add("BathWall", 12, 1.5+j*3, z, 90)
        for x, y in ((0, 0), (0, 12)): add("Corner", x, y, z)
        if f < 2: add("Corner", 18, 0, z) if f == 0 else None
        if f < FLOORS: add("Stairs", 7.5, 9, z) if f < FLOORS else None
    z = Z0+FLOORS*3
    add("StairRail", 7.5, 9, z); add("RoofHouse", 7.5, 9.5, z, 0)
    for i in range(4):
        add("ParapetBroken" if i == 3 else "Parapet", 1.5+i*3, 0, z); add("Parapet", 1.5+i*3, 12, z, 180)
    for j in range(4): add("Parapet", 0, 1.5+j*3, z, -90)
    add("VentShaft", 2.6, 8, z); add("VentPipe", 4.4, 3, z); add("AntennaMast", 10.4, 6.5, z)
    add("Entrance", 7.5, 0, Z0)
    for n, x, y, f, a in (("Sofa", 3, 5.3, 0, 0), ("Television", 1.6, 1.0, 0, 200), ("Table", 4.4, 2.6, 0, 20), ("Chair", 3.4, 2.3, 0, 100), ("Radiator", 4.5, .35, 0, 180), ("KitchenUnit", 1.6, 11.4, 0, 0),
                          ("Stove", 2.8, 11.45, 0, 0), ("Fridge", .6, 11.3, 0, 20), ("BedFrame", 10.6, 4.9, 1, 0), ("Mattress", 11, 2.6, 1, 60), ("Wardrobe", 11.3, 1.2, 1, -90), ("Bathtub", 14, 11.2, 0, 0), ("Toilet", 12.6, 9.4, 0, 90),
                          ("Washbasin", 12.45, 8.2, 0, 90), ("Mailboxes", 6.25, 1.5, 0, 90), ("Pram", 8.4, 1.2, 0, 40), ("TrashBags", 8.4, 2.6, 0, 0), ("DoorFallen", 11, 7.4, 0, 30)): add(n, x, y, Z0+f*3, a)
    for n, x, y, a in (("RubbleLarge", 19.6, 6, 20), ("RubbleMedium", 17, -1.4, 0), ("RubbleLong", 20.6, 11, 80), ("SlabLeaning", 16.6, 2.4, 0), ("BlockChunk", 22.5, 2, 40), ("PanelFallen", 20.4, -3.4, 30), ("RebarTangle", 18.8, 1, 0), ("DebrisScatter", 14, -2, 0), ("StairFallen", 24, 8, 60)): add(n, x, y, 0 if n != "SlabLeaning" else Z0, a)
    # Forecourt
    for i in range(9):
        for j in range(2 if i != 2 else 4): add("Path", -1.5+i*3, -4-j*3, .05)
    for i in range(9): add("Kerb", -1.5+i*3, -8.65, .02)
    for n, x, y, a in (("Swings", -2.5, -14.5, 15), ("Slide", 3.5, -15.5, 40), ("ClimbDome", 9.5, -13.5, 0), ("Turtle", 14.5, -12, 200), ("Bench", 5.6, -4.4, 0), ("Bench", 11.6, -4.4, 0), ("LitterBin", 9.9, -4.3, 0), ("CarpetRack", -4.6, -4, 80), ("PingPong", 0, -10.5, 10), ("LampPost", 13.6, -8, 180), ("LampBroken", 1.2, -8, 220),
                       ("Van", 20.5, -10.5, 24), ("CarStripped", 26.5, -5.4, -65), ("BinOpen", -2.4, 2, -80), ("BinClosed", -2.4, 4, -96), ("Weeds", -1, .2, 0), ("Weeds", 3, -.8, 40), ("Weeds", 11, -.8, 80), ("Planter", 3.9, -3.6, 0), ("TreeBare", -8, -8, 0), ("TreeBare", 17.6, -17, 90), ("HeatPipeBend", -9, 3, 90), ("HeatPipes", -9, 8.4, 90), ("ScaffoldStairs", 4.5, 13, 180), ("Scaffold", 1.9, 13, 180)): add(n, x, y, 0, a)
    for n, x, y, a in (("CraneBase", 35, 26, 0), ("PipeStack", 30, 12, 20), ("SiteCabin", 36, 6, -70), ("SlabStack", 29, 18, 0), ("Skip", 29.5, 3, 80), ("BrickPallet", 27, 10, 10)): add(n, x, y, 0, a)
    for k in range(3): add("CraneMast", 35, 26, 6+6*k)
    add("CraneTop", 35, 26, 24, 200)
    for i in range(2):
        for j in range(2):
            for k in range(3): add("FrameSlab", 45+i*6, 20+j*3, 3+k*3)
    for x in (42.2, 48, 53.8):
        for y in (18.7, 24.3):
            for k in range(4): add("FrameColumn", x, y, k*3)
    for i in range(7): add("MeshFence", 26.5+i*3.5, -1.2, 0) if i > 0 else None
    for n, x, y, a in (("TowerFar", -26, 52, 12), ("TowerFar", 8, 70, -8), ("SlabFar", 62, 74, -10), ("SlabFar", -58, 22, 80), ("TowerFar", 86, 40, 30)): add(n, x, y, 0, a)
    for i in range(5): add("GarageFront", -15, -1+i*3, 0, 90); add("GarageRoof", -18, -1+i*3, 2.5, 90); add(("GarageDoor", "GarageDoorBent", "GarageDoorUp", "GarageDoor", "GarageDoorUp")[i], -15, -1+i*3, 0, 90)
    for i in range(6): add("GarageSide", -18, -2.5+i*3, 0, 0)
    for i in range(5): add("GarageBack", -21, -1+i*3, 0, 90)
    return out


def pool():
    out = []
    def add(name, x, y, z=0, yaw=0): out.append((name, (x, y, z), yaw))
    # Basin of 12 x 27 m: shallow 12 m, slope 6 m, deep 9 m
    for i in range(4):
        x = 1.5+i*3
        add("PoolSteps" if i == 0 else "PoolWall" if i != 2 else "PoolWallBreach", x, 0, 0, 180)
        if i == 0: add("PoolWall", x, 0, 0, 180)
        for j in range(4): add("PoolFloor", x, 1.5+j*3, -1.4)
        add("PoolSlope", x, 15, -1.4)
        for j in range(3): add("PoolFloor", x, 19.5+j*3, -2.8)
        add("PoolWallDeep", x, 27, 0, 0)
    for s, x, a in ((-1, 0, 90), (1, 12, -90)):
        for j in range(4): add("PoolWall", x, 1.5+j*3, 0, a)
        for j in range(5): add("PoolWallDeep", x, 13.5+j*3, 0, a)
    for x, y, a in ((0, 0, 180), (12, 0, 270), (12, 27, 0), (0, 27, 90)): add("PoolCorner", x, y, 0, a)
    add("PoolLadder", 0, 20, 0, 90); add("DiveTower", 6, 29.1, 0, 0)
    for i in range(4): add("StartBlock", 1.5+i*3, -.7, 0, 180)
    add("LifeguardChair", 14.2, 9, 0, -90); add("ShowerPost", -3, 3, 0, 90); add("PoolCabins", 16.6, 17, 0, -90); add("PoolCabins", 16.6, 22.6, 0, -90)
    for j in range(9):
        for x in (-1.9, 13.9): add("Path", x, 1.4+j*3, .02)
    for i in range(6): add("Path", -1.6+i*3, -1.95, .02); add("ConcreteFence", -4+i*3.05, -6, 0)
    add("Weeds", 4, 11, -1.4); add("Weeds", 9.4, 16, -2.0); add("RubbleSmall", 9, 3, -1.35); add("TyreStack", 3.4, 20, -2.8); add("Bench", -3, 9, 0, 90); add("Bench", -3, 13, 0, 90); add("TreeBare", -7, 20); add("LampPost", -4.4, 16, 0, 90)
    add("SlabFar", 10, 62, 0, 4); add("TowerFar", 54, 46, 0, 20); add("TowerFar", -36, 50, 0, -20)
    return out


VIEWS = {
    "block": dict(place=block, hole=None, shots=dict(
        flat=((-9, -22, 3.2), (9, 4, 5.6), 24), puin=((33, -12, 1.75), (16, 5, 4.6), 24), achter=((-6, 27, 1.75), (10, 10, 6.4), 24),
        kamer=((5.5, .7, 1.85), (1.6, 7.6, 1.15), 17, 3.6), trap=((6.7, .55, 1.85), (7.75, 9, 2.0), 17, 3.6), bouw=((20, -9, 1.75), (38, 20, 8.5), 24), garages=((-7.5, -7, 1.75), (-16, 7, 1.9), 22), boven=((-24, -30, 30), (13, 6, 3), 30))),
    "pool": dict(place=pool, hole=(0, 12, 0, 27), shots=dict(zwembad=((-3.4, -4.4, 2.1), (7.6, 16, .1), 22), bad=((3, 8.5, .3), (7.4, 27, 1.6), 22))),
}
