"""Where the furniture and the litter of Crash stand. Rooms are listed by hand, the street is scattered.

Everything is added after the rest of the district, so earlier placements keep their order.
verify.py checks that nothing here closes a route, a window, a start or a bomb site.
"""
from collections import defaultdict
from math import cos, floor, hypot, radians, sin
from random import Random

import blocks
import furniture
import town

GROUPS = ("Furniture", "Litter", "Loose")
UP = blocks.UPPER
LOW = blocks.GROUND
# Bomb sites A and B with the kneeling player around them.
SITES = ((-1.85, 25.0), (46.9, -10.4))

# Wall, distance along it, model, turn away from square, gap to the wall.
# Lantern houses use the 12 x 10 template of blocks.py. Front F is -Y, back B is +Y,
# left L is -X, right R is +X. C is the stair cheek and D the divider with the paintings, seen from the main room.
# O places a model freely: x, y and the turn.
LIVING = {
    LOW: (("F", -.9, "SofaRed"), ("F", .95, "Nightstand"), ("R", -3.95, "ArmChair", 38, .3),
          ("B", 4.4, "Television"), ("B", -.9, "Sideboard"), ("O", 3.4, -1.6, "RugRed", 90), ("O", 3.1, 2.6, "FloorPapers", 20),
          ("O", -1.9, 3.3, "PlasterFall", 0), ("B", -4.6, "Cartons")),
    UP: (("B", .75, "BedBlue"), ("B", -.55, "Nightstand"), ("R", .25, "Wardrobe"), ("C", -.6, "Desk"),
         ("O", -2.0, -.6, "Chair", 80), ("O", 3.7, -.9, "RugBlue", 90), ("O", -.6, -2.6, "FloorPapers", 200),
         ("F", -.9, "Bookcase")),
}
FLAT = {
    LOW: (("F", -.9, "SofaGreen"), ("O", -.9, -2.85, "LowTable", 4), ("R", -.55, "Sideboard"), ("B", 4.6, "Fridge"),
          ("B", 3.75, "Sideboard"), ("O", 3.0, -.4, "DiningTable", 12), ("O", 3.0, -1.2, "Chair", 190), ("O", 2.75, .5, "ChairFallen", 35),
          ("B", -.9, "Bookcase"), ("O", 3.3, 2.7, "PlasterFall", 180), ("B", -4.6, "LaundryBasket"), ("O", .7, 2.4, "FloorPapers", 0),
          ("D", -1.1, "ArmChair"), ("D", .1, "Nightstand"), ("O", 4.6, -3.4, "TyrePile", 0), ("O", 1.5, -2.6, "RugBlue", 90)),
    UP: (("B", 1.1, "BedRed"), ("B", .2, "Nightstand"), ("R", .1, "Wardrobe"), ("C", -.9, "Television"),
         ("O", -1.6, -.9, "Cushions", 95), ("O", 3.9, -1.2, "RugRed", 90), ("F", -.95, "Desk"), ("O", -.95, -3.55, "Chair", 170),
         ("O", 3.25, 2.4, "MattressFloor", 80), ("O", -.6, 2.2, "PlasterFall", 90),
         ("O", 1.15, .8, "SofaGreen", 0), ("O", 1.15, -.35, "LowTable", 6), ("B", 5.15, "Cartons")),
}
SQUAT = {
    LOW: (("F", -.9, "SofaRed"), ("R", -.55, "ArmChair"), ("O", 3.0, -.8, "MattressFloor", 25),
          ("O", 2.3, 1.8, "StreetTrash", 40), ("B", -.9, "StoreShelf"), ("B", -4.6, "Sacks"), ("O", -1.9, -.4, "PlasterFall", 90),
          ("F", 4.7, "Stool", 0, .2), ("O", 1.6, -2.9, "FloorPapers", 70),
          ("D", -.7, "Sideboard")),
    UP: (("B", .9, "MattressFloor", 90), ("R", .1, "Bookcase"), ("C", -.6, "Sideboard"), ("O", 3.4, -.9, "DiningTable", 80),
         ("O", 2.7, -.7, "Chair", 95), ("O", 4.1, -1.5, "Stool", 0), ("F", -.95, "Cartons"), ("O", -1.4, 1.2, "FloorPapers", 10),
         ("O", 1.5, -2.6, "PlasterFall", 0), ("O", .7, .72, "ArmChair", 5), ("O", .6, -.2, "LowTable", -12)),
}
FAMILY = {
    LOW: (("F", -1.4, "SofaGreen"), ("F", .3, "Bookcase"), ("O", -1.1, -2.75, "LowTable", -5), ("R", -.55, "Television"),
          ("B", 5.2, "Fridge"), ("B", 4.1, "Sideboard"), ("O", 3.3, .3, "DiningTable", -8), ("O", 3.35, 1.05, "Chair", 4),
          ("O", 3.1, -.45, "Chair", 172), ("B", -1.0, "Wardrobe"), ("B", -4.6, "Cartons"), ("O", .9, 2.9, "PlasterFall", 90),
          ("O", 1.35, -.7, "RugBlue", 90), ("D", -.7, "SofaRed"), ("O", 1.35, -.7, "LowTable", 93)),
    UP: (("B", .1, "BedBlue"), ("B", 1.65, "BedRed"), ("B", .875, "Nightstand"), ("R", .1, "Wardrobe"), ("C", -1.1, "Sideboard"),
         ("C", 1.0, "LaundryBasket"), ("O", -.9, 1.1, "RugRed", 90), ("F", -.95, "Desk"), ("O", -.95, -3.6, "Chair", 160),
         ("O", 3.7, -.7, "ArmChair", -75), ("O", 3.7, 2.0, "FloorPapers", 0),
         ("O", 1.15, .92, "SofaRed", 0), ("O", 1.15, 0, "LowTable", -4), ("O", 1.15, -.05, "RugBlue", 0)),
}
# The large flats have room for more.
CROWDED = {LOW: (*SQUAT[LOW], ("B", 4.4, "Cartons"), ("O", 3.9, 1.0, "ChairFallen", 60), ("O", 1.4, .6, "DiningTable", 70),
                 ("O", 1.4, -.65, "Chair", 170), ("R", -3.8, "FileCabinet")),
           UP: (*SQUAT[UP], ("B", 2.1, "FileCabinet"), ("O", 2.4, 2.2, "Cushions", 30))}
# In the order of district.HOUSES, so the two Flats differ.
LANTERN = {"BlueHouse": (LIVING,), "Balconies": (FAMILY,), "Flats": (FLAT, CROWDED), "Residence": (SQUAT,)}
SCALE = {"Balconies": (13.15/12, 1.328), "Flats": (16.26/12, .973), "BlueHouse": (.82, .988), "Residence": (13.7/12, 1.022)}

# Shops keep a lane of 2.3 m between the front and back door. Distances are metres.
LAUNDRY = (("L", -2.2, "Washer"), ("L", -1.5, "Washer"), ("L", -.8, "Washer"), ("L", -.1, "Washer"), ("L", .75, "LaundryBasket"),
           ("R", -1.6, "ShopCounter"), ("R", .9, "ClothesRail"), ("R", 2.3, "LaundryBasket"), ("L", 2.0, "StoreShelf"),
           ("O", -1.9, -.9, "FloorPapers", 0), ("O", .4, 1.7, "PlasterFall", 10))
WASHHOUSE = (("R", -2.2, "Washer"), ("R", -1.5, "Washer"), ("R", -.8, "Washer"), ("R", .1, "LaundryBasket"), ("R", 1.8, "StoreShelf"),
             ("L", -1.9, "ClothesRail"), ("L", .3, "Sideboard"), ("O", -2.3, 1.7, "Stool", 0),
             ("O", 1.7, 1.2, "StreetTrash", 0), ("O", -.8, -1.5, "PlasterFall", 90))
WORKSHOP = (("L", -1.6, "Workbench", 0, .21), ("L", .5, "ToolCabinet", 0, .21), ("L", 2.6, "StoreShelf", 0, .21), ("O", 2.9, -1.6, "EngineHoist", 200),
            ("R", 1.1, "TyrePile", 0, .1), ("R", 1.95, "TyrePile", 40, .1), ("R", 3.1, "Cartons"), ("O", -2.6, 1.7, "Stool", 0),
            ("O", 2.1, 1.0, "StreetTrash", 90), ("O", -1.7, -.3, "FloorPapers", 0))
OFFICE = (("L", -2.9, "Desk"), ("O", -1.95, -2.9, "Chair", 80), ("L", -1.5, "FileCabinet"), ("L", -.95, "FileCabinet"),
          ("L", 1.2, "StoreShelf"), ("L", 3.1, "StoreShelf"), ("R", -3.0, "StoreShelf"), ("R", -1.1, "Cartons"),
          ("R", 1.0, "Sacks"), ("R", 2.6, "Cartons"), ("O", -.5, -1.2, "FloorPapers", 90), ("O", .6, 2.6, "PlasterFall", 90))
# A garden wall crosses the east end of this one.
STORAGE = (("L", -2.0, "Sacks"), ("L", -.1, "StoreShelf"), ("L", 1.7, "StoreShelf"), ("L", 3.5, "ProduceCrates"),
           ("R", -2.4, "Cartons"), ("R", -1.0, "ProduceCrates"), ("R", .9, "StoreShelf"),
           ("O", .3, 1.3, "PlasterFall", 90), ("O", -.4, -1.9, "FloorPapers", 0))
GROCER = (("L", -1.2, "StoreShelf"), ("L", .7, "StoreShelf"), ("O", 3.0, -.4, "ShopCounter", -90), ("R", 2.05, "Cartons"),
          ("O", -2.3, 2.35, "Sacks", 0), ("O", -2.4, -2.35, "ProduceCrates", 180), ("O", 2.5, -2.35, "ProduceCrates", 180),
          ("O", -.7, .6, "StreetTrash", 0))
SHOPS = {"Laundry": (LAUNDRY, WASHHOUSE), "Workshop": (WORKSHOP,), "Depot": (OFFICE, STORAGE), "BackShop": (GROCER,)}

# These two have rooms of their own. O takes metres in the frame of the building.
SPECIAL = {
    "TerraceKitchen": {
        LOW: ((2.0, 3.55, "StoreShelf", 0), (4.25, -2.9, "ProduceCrates", -90), (4.3, 2.2, "Sacks", -90), (4.2, -1.2, "Cartons", -90),
              (.4, -1.2, "FloorPapers", 0)),
        UP: ((-.35, 3.45, "DiningTable", 0), (-.35, 2.75, "Chair", 178), (-1.35, 3.4, "Chair", 85), (.74, -.85, "Fridge", -90),
             (-.7, .1, "RugBlue", 90)),
    },
    "Pharmacy": {
        LOW: ((3.2, -1.3, "Chair", -90), (3.2, -.7, "Chair", -86), (3.2, .5, "Chair", -93), (3.32, 1.7, "Sideboard", -90),
              (-2.3, 4.05, "StoreShelf", 0), (-5.0, 3.9, "Cartons", 0), (-1.6, .5, "FloorPapers", 30), (1.2, 1.6, "PlasterFall", 0),
              (-5.6, -2.9, "FileCabinet", 90)),
        UP: ((-2.9, -3.85, "Desk", 180), (-2.9, -3.0, "Chair", 5), (-5.6, -1.55, "FileCabinet", 90), (-5.6, -1.05, "FileCabinet", 90),
             (-5.7, 1.35, "Bookcase", 90), (-2.55, 3.95, "Sideboard", 0), (3.05, .3, "SofaRed", -90), (.6, .2, "RugRed", 90),
             (-2.4, .6, "FloorPapers", 0), (.05, 4.0, "Nightstand", 0), (1.0, -1.9, "PlasterFall", 0)),
    },
}
TURN = {"F": 180, "B": 0, "L": 90, "R": -90, "C": 90, "D": 90}


def turned(x, y, yaw, u, v):
    c, s = cos(radians(yaw)), sin(radians(yaw))
    return x+u*c-v*s, y+u*s+v*c


def rooms(g, houses):
    """Furnish every building that players can enter."""
    back = {name: max(y for _, y, _ in part["verts"]) for name, part in g.parts.items() if part["group"] in GROUPS}
    count = defaultdict(int)

    def put(name, origin, u, v, floor_z, yaw):
        x, y, turn = origin
        g.instance(name, (*turned(x, y, turn, u, v), floor_z), turn+yaw)

    def furnish(origin, items, sides, floor_z, scale=(1, 1)):
        for wall, *rest in items:
            if wall == "O":
                u, v, name, yaw = rest
                put(name, origin, u*scale[0], v*scale[1], floor_z, yaw)
                continue
            along, name, twist, gap = (*rest, 0, .02)[:4] if len(rest) < 4 else rest
            reach = back[name]+gap
            across = wall in "FB"
            line = sides[wall]
            inward = line-reach if line > 0 else line+reach
            u, v = (along*scale[0], inward) if across else (inward, along*scale[1])
            put(name, origin, u, v, floor_z, TURN[wall]+twist)

    for name, i, j, yaw in houses:
        origin = (*town.xy(i, j), yaw)
        nth = count[name]
        count[name] += 1
        if name in LANTERN:
            a, b = SCALE[name]
            sides = dict(F=-4.69*b, B=4.69*b, L=-5.69*a, R=5.69*a, C=-3.19*a, D=-.36*a)
            for level, items in LANTERN[name][nth].items():
                furnish(origin, items, sides, level, (a, b))
        elif name in SHOPS:
            w, d, _ = g.parts[name]["boxes"][0][1]
            sides = dict(F=.32-d/2, B=d/2-.32, L=.32-w/2, R=w/2-.32)
            furnish(origin, SHOPS[name][nth], sides, LOW)
        elif name in SPECIAL:
            for level, items in SPECIAL[name].items():
                for u, v, model, turn in items:
                    put(model, origin, u, v, level, turn)


class Ground:
    """Looks up what stands on the street, so that litter ends up beside it and not in it."""

    def __init__(self, g):
        self.cells = defaultdict(list)
        self.paving = defaultdict(list)
        for key, (x, y, z), yaw in g.layout:
            part = g.parts[key]
            if part["group"] == "Litter" or key == "Roads":
                continue
            for (u, v, h), (w, d, height), angle in part["boxes"]:
                if z+h-height/2 < .6:
                    self.add(self.cells, *turned(x, y, yaw, u, v), w/2, d/2, yaw+angle, z+h+height/2)
            if key in ("Impact", "Nose", "Tail"):
                continue
            if key == "Kerbs":
                verts = part["verts"]
                for face, slot in zip(part["faces"], part["ids"]):
                    points = [verts[k] for k in face]
                    if part["slots"][slot] == "cement" and min(p[2] for p in points) > .06:
                        self.quad(points)

    @staticmethod
    def add(grid, x, y, a, b, yaw, top):
        c, s = cos(radians(yaw)), sin(radians(yaw))
        rx, ry = abs(a*c)+abs(b*s), abs(a*s)+abs(b*c)
        for i in range(floor(x-rx), floor(x+rx)+1):
            for j in range(floor(y-ry), floor(y+ry)+1):
                grid[i, j].append((x, y, a, b, c, s, top))

    def quad(self, p):
        x, y = (sum(q[k] for q in p)/4 for k in (0, 1))
        ux, uy = p[1][0]-p[0][0], p[1][1]-p[0][1]
        w, d = hypot(ux, uy), hypot(p[2][0]-p[1][0], p[2][1]-p[1][1])
        c, s = ux/w, uy/w
        rx, ry = abs(w*c/2)+abs(d*s/2), abs(w*s/2)+abs(d*c/2)
        for i in range(floor(x-rx), floor(x+rx)+1):
            for j in range(floor(y-ry), floor(y+ry)+1):
                self.paving[i, j].append((x, y, w/2, d/2, c, s, p[0][2]))

    @staticmethod
    def top(grid, x, y, grow=0.):
        best = 0.
        for cx, cy, a, b, c, s, top in grid.get((floor(x), floor(y)), ()):
            u, v = (x-cx)*c+(y-cy)*s, (y-cy)*c-(x-cx)*s
            if abs(u) < a+grow and abs(v) < b+grow:
                best = max(best, top)
        return best

    def level(self, points):
        """Height of a free, even piece of street under all points, or None."""
        if any(self.top(self.cells, x, y) > .02 for x, y in points):
            return None
        heights = {round(self.top(self.paving, x, y, .01), 3) for x, y in points}
        return heights.pop() if len(heights) == 1 else None


def inside(x, y, outline):
    """True for a point within the playable perimeter."""
    hit = False
    for (a, b), (c, d) in zip(outline, outline[1:]+outline[:1]):
        if (b > y) != (d > y) and x < (c-a)*(y-b)/(d-b)+a:
            hit = not hit
    return hit


def streets(g, houses):
    """Soil against the walls, gravel and dirt on the road, leaves under trees, trash by the bins."""
    ground = Ground(g)
    outline = [town.xy(*p) for p in town.EDGE]
    rng = Random(1207)
    used = defaultdict(list)
    width = {name: max(hypot(x, y) for x, y, _ in part["verts"])
             for name, part in g.parts.items() if part["group"] == "Litter"}

    def room(kind, x, y, space):
        return all(hypot(x-a, y-b) > space for a, b in used[kind[:5]]) and \
            all(hypot(x-a, y-b) > width[kind]+1.1 for a, b in SITES)

    def place(kind, x, y, yaw, space, probes):
        if not inside(x, y, outline) or not room(kind, x, y, space):
            return False
        z = ground.level([turned(x, y, yaw, u, v) for u, v in probes])
        if z is None:
            return False
        used[kind[:5]].append((x, y))
        g.instance(kind, (round(x, 3), round(y, 3), z), round(yaw, 1))
        return True

    def against(kind, length, reach, step, space, chance):
        """Follow the foot of every wall and lay a drift where the wall is whole."""
        lines = []
        for key, (x, y, _), yaw in g.layout:
            if key not in WALLS:
                continue
            for (u, v, h), (w, d, height), angle in g.parts[key]["boxes"]:
                if h-height/2 > .3 or height < .9 or max(w, d) < length:
                    continue
                cx, cy = turned(x, y, yaw, u, v)
                for turn, run, off in ((0, w, d/2), (90, d, w/2), (180, w, d/2), (270, d, w/2)):
                    if run >= length:
                        lines.append((cx, cy, yaw+angle+turn, run, off))
        for cx, cy, turn, run, off in lines:
            for k in range(max(1, int((run-length)/step)+1)):
                along = min(k*step+rng.uniform(0, .5*step), run-length)-(run-length)/2
                if rng.random() > chance:
                    continue
                # The face at -v of the box gets a drift whose back (+Y) touches it.
                x, y = turned(cx, cy, turn, along, -off-.01)
                behind = [turned(x, y, turn, length*(t-.5)*.96, .05) for t in (0, .25, .5, .75, 1)]
                if all(ground.top(ground.cells, *p) > .5 for p in behind):
                    place(kind, x, y, turn, space,
                          [(length*(t-.5), -v) for t in (0, .25, .5, .75, 1) for v in (.03, reach/2, reach)])

    against("DriftLong", 3.2, .8, 4.2, 3.4, .62)
    against("DriftShort", 1.7, .8, 2.6, 2.2, .5)
    against("PlasterFall", 2.4, 1.1, 5.5, 7., .5)

    west, east = min(p[0] for p in outline), max(p[0] for p in outline)
    south, north = min(p[1] for p in outline), max(p[1] for p in outline)

    def scatter(kind, count, space, w, d, around=None):
        probes = [(w*i/2, d*j/2) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        for _ in range(count*30):
            if around:
                i, j = rng.choice(around)
                x, y = i+rng.gauss(0, 1.1), j+rng.gauss(0, 1.1)
            else:
                x, y = rng.uniform(west, east), rng.uniform(south, north)
            count -= place(kind, x, y, rng.uniform(0, 360), space, probes)
            if not count:
                break

    trees = [p[:2] for key, p, _ in g.layout if key in ("TallDate", "BentDate", "Poplar") and inside(*p[:2], outline)]
    bins = [p[:2] for key, p, _ in g.layout if key in ("Dumpster", "Pallets", "WhiteDrum", "BlueDrum", "PhoneKiosk")]
    scatter("DirtWide", 46, 6.5, 3.2, 2.1)
    scatter("DirtRound", 44, 5., 1.8, 1.6)
    scatter("GravelA", 66, 4.4, 2.2, 1.6)
    scatter("GravelB", 58, 4.4, 1.6, 1.8)
    scatter("LeafScatter", 34, 1.8, 1.4, 1., trees)
    scatter("StreetTrash", 22, 2.6, 1.2, 1., bins)
    scatter("StreetTrash", 14, 8., 1.4, 1.2)


WALLS = {"Cafe", "Arches", "Pharmacy", "BlueHouse", "Balconies", "Flats", "Depot", "Laundry", "BackShop", "TerraceKitchen",
         "Residence", "Workshop", "Annex", "Stores", "Garage", "Gardens", "Parcels"}


# Free spots on top of the furniture, as x and y in the frame of the piece. The models leave these empty.
TOPS = {
    "DiningTable": ((.05, -.22), (-.52, -.2), (.52, -.05), (-.05, .28)),
    "LowTable": ((-.36, .12), (.36, -.14), (-.32, -.16)),
    "ShopCounter": ((-.85, -.2), (.1, -.22), (.25, .1)),
    "Sideboard": ((-.68, -.12), (-.12, -.12), (.34, -.12), (.68, .1)),
    "Workbench": ((.1, -.24), (.82, -.2)),
    "FileCabinet": ((-.1, -.08), (.09, .1)),
    "Stool": ((.02, .03),),
}
LOOSE = ("CanRed", "BottleGreen", "CanBlue", "BottleClear", "FoodTin")


def loose(g):
    """Cans and bottles on the furniture. Unlike the rest they fly away when somebody shoots them."""
    rng = Random(2312)
    for key, (x, y, z), yaw in list(g.layout):
        if key not in TOPS:
            continue
        top = max(h+height/2 for (_, _, h), (_, _, height), _ in g.parts[key]["boxes"] if h < 1.2)
        for u, v in TOPS[key]:
            if rng.random() < .55:
                g.instance(rng.choice(LOOSE), (*turned(x, y, yaw, u, v), z+top), round(rng.uniform(0, 360), 1))


def build(g, houses):
    furniture.build(g)
    # The generator places each new part at the origin. Only the lists above count.
    g.layout[:] = [p for p in g.layout if g.parts[p[0]]["group"] not in GROUPS]
    rooms(g, houses)
    streets(g, houses)
    loose(g)
