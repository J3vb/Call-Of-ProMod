"""Helpers for the older service weapons: drawing coordinates, lofted stocks and extra finishes.

Contours are measured in millimetres on a public side view of the real gun: u along the gun, v down.
"""

from math import cos, pi, radians, sin, tau
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "service"), str(HERE.parent)]
import surface
from mathutils import Matrix, Vector

# Phosphate steel, oiled dark walnut and red-brown birch next to the shared finishes.
surface.FINISH.update({
    "phosphate": dict(base=(.120, .122, .128), rough=.46, metal=1, edge=(.46, .46, .48), wear=1, bump="fine", depth=.12),
    "gunblue": dict(base=(.092, .104, .118), rough=.42, metal=1, edge=(.44, .46, .48), wear=1, bump="fine", depth=.08),
    "armory": dict(base=(.170, .156, .136), rough=.36, metal=1, edge=(.52, .49, .45), wear=1, bump="brush", depth=.03),
    "honey": dict(base=(.290, .135, .034), rough=.44, metal=0, edge=(.46, .30, .12), wear=.6, bump="grain", depth=.45),
    "drab": dict(base=(.120, .110, .094), rough=.55, metal=.9, edge=(.34, .33, .31), wear=.8, bump="fine", depth=.12),
    "greened": dict(base=(.080, .108, .100), rough=.44, metal=1, edge=(.42, .47, .45), wear=1, bump="fine", depth=.12),
    "beech": dict(base=(.200, .098, .030), rough=.48, metal=0, edge=(.36, .23, .10), wear=.6, bump="grain", depth=.45),
    "dusk": dict(base=(.062, .034, .024), rough=.50, metal=0, edge=(.20, .13, .09), wear=.6, bump="grain", depth=.45),
    "olivesteel": dict(base=(.092, .097, .080), rough=.46, metal=1, edge=(.42, .43, .40), wear=1, bump="fine", depth=.12),
    "ebonite": dict(base=(.012, .012, .014), rough=.50, metal=0, edge=(.09, .09, .10), wear=.8, bump="pebble", depth=.05),
    "straw": dict(base=(.30, .17, .06), rough=.30, metal=1, edge=(.5, .4, .25), wear=.3, bump="brush", depth=.02),
    "oiled": dict(base=(.100, .042, .019), rough=.50, metal=0, edge=(.23, .12, .06), wear=.6, bump="grain", depth=.45),
    "redwood": dict(base=(.300, .105, .030), rough=.42, metal=0, edge=(.36, .18, .08), wear=.6, bump="grain", depth=.45),
    "checkered": dict(base=(.200, .080, .030), rough=.48, metal=0, edge=(.28, .15, .08), wear=.6, bump="checker", depth=.9),
    "soot": dict(base=(.074, .070, .070), rough=.44, metal=1, edge=(.40, .39, .38), wear=1, bump="fine", depth=.12),
    "wrap": dict(base=(.100, .095, .072), rough=.94, metal=0, edge=(.23, .21, .16), wear=.7, bump="checker", depth=.8,
                 patches=((.070, .066, .050),)),
    "cartridge": dict(base=(.52, .33, .115), rough=.34, metal=1, edge=(.70, .50, .24), wear=.4, bump="brush", depth=.02),
    "hull": dict(base=(.230, .030, .020), rough=.50, metal=0, edge=(.40, .16, .11), wear=.5, bump="mould", depth=.10),
    "canvas": dict(base=(.098, .070, .040), rough=.88, metal=0, edge=(.21, .165, .10), wear=.8, bump="paint", depth=.35,
                   patches=((.078, .056, .032),)),
    "sheet": dict(base=(.300, .185, .072), rough=.62, metal=0, edge=(.24, .20, .15), wear=.9, bump="paint", depth=.25,
                  patches=((.150, .040, .018), (.085, .090, .042))),
    "fieldgreen": dict(base=(.062, .078, .046), rough=.55, metal=.1, edge=(.26, .26, .23), wear=.8, bump="paint", depth=.22),
    "smokegrey": dict(base=(.235, .255, .200), rough=.55, metal=.1, edge=(.20, .18, .15), wear=.9, bump="paint", depth=.2),
    "castiron": dict(base=(.050, .062, .034), rough=.55, metal=.3, edge=(.17, .18, .13), wear=.8, bump="paint", depth=.55),
    "varnished": dict(base=(.095, .052, .030), rough=.42, metal=.4, edge=(.30, .26, .21), wear=.9, bump="paint", depth=.5),
    "redlead": dict(base=(.260, .085, .034), rough=.55, metal=.2, edge=(.40, .26, .17), wear=1, bump="paint", depth=.35),
    "chequer": dict(base=(.015, .015, .016), rough=.46, metal=0, edge=(.10, .10, .10), wear=.6, bump="checker", depth=.9),
    "knurled": dict(base=(.120, .113, .102), rough=.38, metal=1, edge=(.34, .34, .35), wear=.9, bump="checker", depth=.8),
})
# Radii and lengths in millimetres: rim, groove, base, shoulder, neck start, case, whole round, mouth.
CARTRIDGES = {
    "30-06": (6.0, 5.2, 5.95, 49.5, 54, 63.3, 84.8, 4.3),
    "7.62x54": (7.2, 6.1, 6.2, 39.5, 45, 53.7, 77, 4.25),
    "303": (6.85, 5.8, 5.85, 45.5, 48.5, 56.4, 78, 4.3),
    "455": (6.6, 6.0, 6.1, 17, 18, 19.3, 31.2, 5.9),
    "7.92": (5.98, 5.2, 5.95, 45.5, 49.5, 57, 80.5, 4.55),
}
_wear = surface.wear_graph


def wear_graph(material, finish, edge_radius=.07):
    f = surface.FINISH[finish]
    g, colour, orm, normal, rough, metal = _wear(material, finish, edge_radius)
    if f["bump"] == "grain":
        # Long irregular figure along the gun, fine pores and a few darker oil patches.
        place = g.node("TexCoord").outputs["Object"]
        bend = g.node("TexNoise", inputs={"Vector": g.node("Mapping", inputs={"Vector": place, "Scale": (.05, .25, .25)}).outputs[0],
                                         "Scale": 1.0, "Detail": 2.0}).outputs["Color"]
        path = g.node("VectorMath", operation='MULTIPLY_ADD', inputs={0: bend, 1: (0, 3.2, 3.2), 2: place}).outputs[0]
        fibre = lambda x, y, scale, detail: g.noise(g.node("Mapping", inputs={"Vector": path, "Scale": (x, y, y)}).outputs[0], scale, detail, .6)
        broad, thin = g.ramp(fibre(.045, 1, .85, 4.0), .40, .62), g.ramp(fibre(.06, 4, 1.4, 5.0), .44, .60)
        pore = g.ramp(fibre(.075, 8, 2.0, 3.0), .53, .68)
        oil = g.ramp(g.noise(place, .16, 3.0), .48, .70)
        shade = g.math("SUBTRACT", 1.45, g.math("MULTIPLY", broad, .50))
        for mask, amount in ((thin, .42), (pore, .50), (oil, .30)):
            shade = g.math("MULTIPLY", shade, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", mask, amount)))
        tone = g.node("CombineColor", inputs={0: shade, 1: g.math("POWER", shade, 1.25), 2: g.math("POWER", shade, 1.4)}).outputs[0]
        mix = g.node("Mix", data_type='RGBA', blend_type='MULTIPLY')
        mix.inputs[0].default_value = 1
        g.tree.links.new(colour, mix.inputs[6])
        g.tree.links.new(tone, mix.inputs[7])
        colour = mix.outputs[2]
        normal = g.node("Bump", inputs={"Strength": f["depth"], "Distance": .04, "Height": g.math("SUBTRACT", 1.0, pore),
                                        "Normal": normal}).outputs[0]
    if f["metal"] > .5 and finish != "void":
        # Service wear: cloudy tone, small pits, and polish that spreads from the edges over the faces.
        place = g.node("TexCoord").outputs["Object"]
        cloud, pit = g.noise(place, .9, 4.0, .6), g.noise(place, 7.0, 5.0, .68)
        shade = g.math("ADD", .50, g.math("ADD", g.math("MULTIPLY", g.ramp(cloud, .32, .68), .45), g.math("MULTIPLY", g.ramp(pit, .34, .66), .55)))
        mix = g.node("Mix", data_type='RGBA', blend_type='MULTIPLY')
        mix.inputs[0].default_value = 1
        g.tree.links.new(colour, mix.inputs[6])
        g.tree.links.new(g.node("CombineColor", inputs={0: shade, 1: shade, 2: shade}).outputs[0], mix.inputs[7])
        flat = g.node("NewGeometry").outputs["Normal"]
        soft = g.node("Bevel", samples=8, inputs={"Radius": .22}).outputs[0]
        bend = g.math("SUBTRACT", 1.0, g.node("VectorMath", operation='DOT_PRODUCT', inputs={0: flat, 1: soft}).outputs["Value"])
        inside = g.node("AmbientOcclusion", samples=8, inside=True, inputs={"Distance": .5}).outputs["AO"]
        rim = g.math("MULTIPLY", g.ramp(bend, .004, .11), g.ramp(g.math("SUBTRACT", 1.0, inside), .12, .5))
        rim = g.math("MULTIPLY", rim, g.math("ADD", .25, g.math("MULTIPLY", g.ramp(pit, .36, .62), .6)))
        rim = g.math("MULTIPLY", rim, f["wear"], clamp=True)
        colour = g.blend(rim, mix.outputs[2], (*f["edge"], 1))
        rough = g.math("ADD", rough, g.math("MULTIPLY", g.math("SUBTRACT", .5, pit), .35), clamp=True)
        orm = g.node("CombineColor", inputs={0: g.node("AmbientOcclusion", samples=12, inputs={"Distance": 2.5}).outputs["AO"],
                                             1: rough, 2: metal}).outputs[0]
        normal = g.node("Bump", inputs={"Strength": .10, "Distance": .03, "Height": pit, "Normal": normal}).outputs[0]
    for i, patch in enumerate(f.get("patches", ())):
        # Soft sprayed camouflage bands.
        place = g.node("VectorMath", operation='ADD', inputs={0: g.node("TexCoord").outputs["Object"], 1: (17.0 * i, 9.0, 4.0 * i)}).outputs[0]
        colour = g.blend(g.math("MULTIPLY", g.ramp(g.noise(place, .075, 2.0), .53, .60), .92), colour, (*patch, 1))
    if f["bump"] == "checker":
        # Crossed grooves on the side faces, 1.3 mm apart.
        axes = g.node("SeparateXYZ", inputs={0: g.node("TexCoord").outputs["Object"]})
        x, z = axes.outputs[0], axes.outputs[2]
        waves = []
        for a, b in ((.62, 1), (.62, -1)):
            along = g.math("ADD", g.math("MULTIPLY", x, a * tau / .15), g.math("MULTIPLY", z, b * tau / .15))
            waves.append(g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", along, .5))))
        height = g.ramp(g.math("MINIMUM", *waves), .0, .6)
        normal = g.node("Bump", inputs={"Strength": f["depth"], "Distance": .05,
                                        "Height": height, "Normal": normal}).outputs[0]
        colour = g.blend(g.math("MULTIPLY", g.math("SUBTRACT", 1.0, height), .6), colour, (.012, .008, .005, 1))
    return g, colour, orm, normal, rough, metal


surface.wear_graph = wear_graph


class Draft:
    """Maps drawing millimetres to gun space. u0 lands on X 0 and bore on Z 7."""

    def __init__(self, gun, u0, bore, flip=False):
        """Set flip when the muzzle is on the left of the drawing."""
        self.g, self.u0, self.bore, self.sign = gun, u0, bore, -1 if flip else 1

    def X(self, u):
        return self.sign * (u - self.u0) / 10

    def Z(self, v):
        return 7 - (v - self.bore) / 10

    def L(self, *points):
        return [(self.X(p[0]), self.Z(p[1]), *[r / 10 for r in p[2:]]) for p in points]

    def plate(self, points, width, y=0):
        """Side contour. Width, y and corner radii are millimetres too."""
        return self.g.plate(self.L(*points), width / 10, y / 10)

    @staticmethod
    def curve(*points, count=4):
        """Extra points on a smooth line through the given ones (Catmull-Rom). For organic outlines."""
        out = []
        for i in range(len(points) - 1):
            a, b, c, e = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
            for j in range(count):
                t = j / count
                out.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - w) * t * t + (3 * q - p - 3 * r + w) * t ** 3)
                                 for p, q, r, w in zip(a, b, c, e)))
        return out + [points[-1]]

    def turn(self, profile, v=None, n=32, y=0):
        """Lathe around the length of the gun: (u, radius)."""
        return self.g.lathe([(self.X(u), r / 10) for u, r in profile], (0, y / 10, self.Z(self.bore if v is None else v)), n)

    def drill(self, obj, u, r, v=None, depth=18):
        """Drill the muzzle that ends at u."""
        k = self.sign
        self.g.add(self.turn([(u - k * depth, r), (u - k * (depth - 1), r)], v, 20), "void", bevel=0)
        return self.g.cut(obj, self.turn([(u - k * (depth - .5), r), (u - k * 1.2, r), (u + k * .1, r + 1.2), (u + k * 2, r + 1.2)], v, 20))

    def butt(self, stations, heel, toe, thick, finish, metal, **kw):
        """Stock with a slanted steel butt plate. heel and toe are the (u, v) ends of the plate line."""
        slope = (toe[0] - heel[0]) / (toe[1] - heel[1])
        line = lambda v, o: (heel[0] + slope * (v - heel[1]) + o, v)
        wood, plate = self.body(stations, **kw), self.body(stations, **kw)
        self.g.cut(wood, self.plate([line(-50, -300), line(-50, thick), line(350, thick), line(350, -300)], 200))
        self.g.meet(plate, self.plate([line(-50, 0), line(-50, thick - .3), line(350, thick - .3), line(350, 0)], 200))
        self.g.add(plate, metal, bevel=.08)
        for v in (heel[1] + 18, toe[1] - 20):
            u = line(v, 0)[0]
            self.g.add(self.g.lathe([(self.X(u - .5), .4), (self.X(u + 1.5), .4)], (0, 0, self.Z(v)), 14), "worn", bevel=.02)
        return wood

    def cast(self, profile, levels, count, low, high, width=3.4, depth=2.4):
        """Cast grenade shell: turned (height, radius) profile, grooves around it at levels and count grooves along it."""
        half = width / 2
        heights = sorted({round(h, 3) for h, _ in profile} | {round(h + k * half, 3) for h in levels for k in (-1, -.5, .5, 1)}
                         | {low - half, low, high, high + half})
        size = max(r for _, r in profile)
        angles = []
        for i in range(count):
            for k in (-1, -.5, .5, 1):
                angles.append(tau * i / count + k * half / size)
            inner = tau / count - 2 * half / size
            angles += [tau * i / count + half / size + inner * k for k in (.25, .5, .75)]
        ease = lambda x: min(1, max(0, 2 * (1 - x / half)))
        sections = []
        for h in heights:
            (a, p), (b, q) = next((s, t) for s, t in zip(profile, profile[1:]) if s[0] <= h <= t[0])
            r = p + (q - p) * (h - a) / (b - a)
            across = max(ease(abs(h - level)) for level in levels)
            along = min(1, max(0, (h - low + half) / half, 0), max(0, (high + half - h) / half))
            ring = []
            for angle in angles:
                gap = abs((angle * count / tau + .5) % 1 - .5) * tau / count * size
                k = r - depth * max(across, along * ease(gap))
                ring.append((k / 10 * cos(angle), k / 10 * sin(angle)))
            sections.append((h / 10, ring))
        return self.g.loft(sections, "z")

    def split_ring(self, u0, u1, v, inner, outer, finish, foot=None):
        """Scope ring with clamp screws. foot is a list of solids that hold it to the mount."""
        ring = self.turn([(u0, outer), (u1, outer)], v, 40)
        self.g.join(ring, self.box(u0, u1, v - 3, v + 3, -outer - 4.5, outer + 4.5), *(foot or []))
        self.g.cut(ring, self.turn([(u0 - 5, inner), (u1 + 5, inner)], v, 40), self.box(u0 - 2, u1 + 2, v - .4, v + .4, -40, 40))
        self.g.add(ring, finish, bevel=.06)
        for s in (-1, 1):
            for u in (u0 + (u1 - u0) * .28, u1 - (u1 - u0) * .28):
                self.g.add(self.g.lathe([(0, .22), (.08, .22), (.12, .14)], (self.X(u), s * (outer + 2) / 10, self.Z(v - 3)), 14, (0, -90, 0)), "worn", bevel=0)

    def stand(self, profile, y=0, u=0, n=40):
        """Turn (height, radius) stations around the vertical. Used for grenades, in millimetres."""
        return self.g.lathe([(h / 10, r / 10) for h, r in profile], (u / 10, y / 10, 0), n, (0, -90, 0))

    def cartridge(self, kind, u, v, y=0, n=20, empty=False):
        """One round pointing forward with its base at u: (brass case, copper bullet)."""
        rim, groove, base, shoulder, neck, case, total, mouth = CARTRIDGES[kind]
        body = [(0, rim - .5), (.4, rim), (1.3, rim), (1.7, groove), (3, groove), (3.8, base), (shoulder, base - .6), (neck, mouth), (case, mouth)]
        if empty:
            body += [(case, mouth - .4), (neck, mouth - .5), (neck - 6, mouth - .5)]
        shell = self.turn([(u, 0), *((u + a, r) for a, r in body), (u + (neck - 6 if empty else case), 0)], v, n, y)
        if empty:
            return shell, None
        nose, tip = mouth - .35, total - case
        curve = [(0, 1), (.25, 1), (.45, .93), (.65, .77), (.82, .53), (.93, .3), (1, .12)]
        return shell, self.turn([(u + case - 1, 0), (u + case - 1, nose), *((u + case + tip * a, nose * r) for a, r in curve), (u + total, 0)], v, n, y)

    def rounds(self, kind, places, bone, n=20):
        for u, v, y in places:
            shell, bullet = self.cartridge(kind, u, v, y, n)
            self.g.add(shell, "cartridge", bone, bevel=0)
            self.g.add(bullet, "copper", bone, bevel=0)

    def charger(self, kind, u, v, pitch, deep=.5, fan=3.0, count=5):
        """Curved strip with rounds above the open action. The lowest round has its base at (u, v)."""
        place, step = [], radians(fan)
        radius = pitch / 10 / step
        start = Vector((self.X(u), 0, self.Z(v)))
        middle = Vector((radius, 0, 0))
        bend = lambda t: (start + middle - Matrix.Rotation(t, 4, 'Y') @ middle, t)
        for i in range(count):
            at, turn = bend(step * i)
            place.append(Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Y'))
        for spot in place:
            for part, finish in zip(self.cartridge(kind, self.u0, self.bore + 70), ("cartridge", "copper")):
                part.data.transform(spot)
                self.g.add(part, finish, "rounds", bevel=0)
        wide, sections = CARTRIDGES[kind][0] / 10 + .13, []
        for k in range(41):
            t = -.62 + (count + .24) * k / 40
            reach = .12 + deep * max(0, sin(pi * k / 40)) ** .6
            at, turn = bend(step * t)
            spot = Matrix.Translation(at) @ Matrix.Rotation(turn, 4, 'Y')
            shape = [(reach, -wide), (-.04, -wide), (-.15, .12 - wide), (-.15, wide - .12), (-.04, wide), (reach, wide),
                     (reach, wide - .08), (0, wide - .08), (-.07, wide - .16), (-.07, .16 - wide), (0, .08 - wide), (reach, .08 - wide)]
            sections.append((k, [spot @ Vector((x, y, 0)) for x, y in shape]))
        strip = self.g.loft([(k, [(p.x, p.y) for p in points]) for k, points in sections], "z")
        ring = [p for _, points in sections for p in points]
        for vertex, point in zip(strip.data.vertices, ring):
            vertex.co = point
        self.g.add(strip, "gunblue", "clip", bevel=0)

    def single(self, kind, u, v, empty=False):
        """One loose cartridge in the open action."""
        for part, finish in zip(self.cartridge(kind, u, v, empty=empty), ("cartridge", "copper")):
            if part:
                self.g.add(part, finish, "round", bevel=0)

    def fuse(self, h, reach=(27.5, 33.5, 33)):
        """Zinc grenade fuse at height h: head, lever, pull ring."""
        g, d = self.g, self
        g.add(d.stand([(h, 11), (h + 9, 11), (h + 10, 9.6), (h + 14, 9.6)], n=32), "satin", bevel=.05)
        head = g.extrude([(-1.15, (h + 8) / 10), (1.0, (h + 8) / 10), (1.25, (h + 13) / 10, .2), (1.7, (h + 20) / 10, .2), (1.6, (h + 25) / 10, .3), (-1.3, (h + 25) / 10, .3), (-1.7, (h + 20) / 10, .2)], -.75, .75)
        g.cut(head, g.box((.2, 0, (h + 24) / 10), (3.0, .7, .5)))
        g.add(head, "drab", bevel=.08, segments=3)
        lever = g.bar([(1.3, (h + 26) / 10), (-1.7, (h + 26) / 10, .3), (-2.5, (h + 18) / 10, .8), (-reach[0] / 10, (h - 6) / 10, 2), (-reach[1] / 10, (h - 30) / 10, 4), (-reach[2] / 10, (h - 68) / 10)], 1.3, .13)
        g.add(lever, "fieldgreen", bevel=.04)
        g.add(g.rod((.95, -1.15, (h + 18) / 10), (.95, 1.15, (h + 18) / 10), .13, 14), "worn", bevel=.03)
        ring = g.rod((0, -.1, 0), (0, .1, 0), 1.5, 40)
        g.cut(ring, g.rod((0, -1, 0), (0, 1, 0), 1.28, 36))
        g.add(g.move(ring, (1.25, -1.35, (h + 7) / 10), (22, 0, 24)), "worn", bevel=.07, segments=3)

    def gear(self, u, v, y0, y1, r, teeth, depth=.6):
        """Knurled drum across the gun."""
        points = []
        for i in range(teeth):
            for t, k in ((0, 0), (.3, 0), (.5, depth), (.8, depth)):
                a = tau * (i + t) / teeth
                points.append((self.X(u) + (r - k) / 10 * cos(a), self.Z(v) + (r - k) / 10 * sin(a)))
        return self.g.extrude(points, y0 / 10, y1 / 10)

    def cross(self, u, v, y0, y1, r, n=24):
        """Cylinder across the gun."""
        return self.g.rod((self.X(u), y0 / 10, self.Z(v)), (self.X(u), y1 / 10, self.Z(v)), r / 10, n)

    def box(self, u0, u1, v0, v1, y0, y1):
        return self.g.box((self.X((u0 + u1) / 2), (y0 + y1) / 20, self.Z((v0 + v1) / 2)),
                          (abs(u1 - u0) / 10, abs(y1 - y0) / 10, abs(v1 - v0) / 10))

    def slot(self, u0, u1, v0, v1, y0, y1):
        """Box with round ends along the gun."""
        r = abs(v1 - v0) / 2 * .98
        return self.plate([(u0, v0, r), (u1, v0, r), (u1, v1, r), (u0, v1, r)], abs(y1 - y0), (y0 + y1) / 2)

    def body(self, stations, step=12, n=28, soften=0):
        """Loft from (u, top, bottom, half width, squareness). Smooth between stations."""
        rows = []
        for a, b in zip(range(len(stations) - 1), range(1, len(stations))):
            p, q = stations[a], stations[b]
            before, after = stations[max(a - 1, 0)], stations[min(b + 1, len(stations) - 1)]
            count = max(1, round((q[0] - p[0]) / step))
            for i in range(count):
                t = i / count
                rows.append([_ease(before, p, q, after, k, t) for k in range(5)])
        rows.append(list(stations[-1]))
        for _ in range(soften):
            rows = [rows[0]] + [[b[0]] + [(a[k] + 2 * b[k] + c[k]) / 4 for k in range(1, 5)]
                                for a, b, c in zip(rows, rows[1:], rows[2:])] + [rows[-1]]
        return self.g.loft([self.g.pill(self.X(u), 0, self.Z((top + low) / 2), half / 10, (low - top) / 20, power, n)
                            for u, top, low, half, power in rows])


def _ease(p0, p1, p2, p3, k, t):
    """Monotone cubic, so a stock line never overshoots a measured point."""
    if k == 0:
        return p1[0] + (p2[0] - p1[0]) * t
    h = p2[0] - p1[0]
    d = (p2[k] - p1[k]) / h

    def slope(a, b, c):
        left, right = (b[k] - a[k]) / max(b[0] - a[0], 1e-6), (c[k] - b[k]) / max(c[0] - b[0], 1e-6)
        return 0 if left * right <= 0 else 2 * left * right / (left + right)
    m1 = slope(p0, p1, p2) if p0 is not p1 else d
    m2 = slope(p1, p2, p3) if p3 is not p2 else d
    s, c = t * t, t * t * t
    return ((2 * c - 3 * s + 1) * p1[k] + (c - 2 * s + t) * h * m1 + (3 * s - 2 * c) * p2[k] + (c - s) * h * m2)
