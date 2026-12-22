"""Shared finishes and shapes for the service weapons. Units are centimetres."""

from math import atan, cos, degrees, sin, tau

from geometry import Geometry, _bands
from specops.shrike import Finish

# Finish name: Field atlas tile and linear tint.
PAINT = {
    "blued": ("steel", (.40, .38, .37)),
    "worn": ("edge", (.40, .40, .41)),
    "chrome": ("edge", (.80, .80, .80)),
    "satin": ("edge", (.58, .58, .59)),
    "black": ("black", (.80, .76, .72)),
    "plastic": ("polymer", (.42, .39, .37)),
    "pad": ("rubber", (.70, .70, .70)),
    "void": ("rubber", (.18, .18, .18)),
    "olive": ("tan", (.40, .52, .27)),
    "bakelite": ("tan", (.80, .27, .07)),
    "bakelite_dark": ("tan", (.56, .18, .05)),
    "umber": ("leather", (.46, .40, .38)),
    "wood": ("walnut", (.52, .56, .60)),
    "strap": ("webbing", (.45, .55, .35)),
    "bead": ("brass", (1, 1, 1)),
    "white": ("edge", (.95, .97, .92)),
}


class Service(Finish):
    def mesh(self, mat, verts, faces, smooth=False, ring_size=None):
        tile, tint = PAINT[mat]
        verts = list(verts)
        self.tints.extend([(*tint, 1)] * len(verts))
        Geometry.mesh(self, tile, verts, faces, smooth, ring_size)

    def tube(self, mat, profile, z=7, n=24, y=0, power=1.0):
        """Lathe (x, radius) stations around a line along X."""
        self.loft(mat, "x", [(x, y, z, r, r) for x, r in profile], n=n, power=power)

    def pin(self, x, y, z, r=.32):
        s = 1 if y > 0 else -1
        self.rod("worn", (x, y - .1 * s, z), (x, y + .06 * s, z), r, 10)
        self.rod("void", (x, y + .05 * s, z), (x, y + .075 * s, z), r * .5, 6)

    def rim(self, mat, x0, x1, z, outer, inner, n=24, y=0):
        """Open ring around X."""
        stations = [(x0, inner), (x0, outer - .05), (x0 + .05, outer),
                    (x1 - .05, outer), (x1, outer - .05), (x1, inner)]
        verts = [(x, y + r * sin(tau * i / n), z + r * cos(tau * i / n))
                 for x, r in stations for i in range(n)]
        faces = []
        for row in range(len(stations)):
            a, b = row * n, (row + 1) % len(stations) * n
            for i in range(n):
                j = (i + 1) % n
                faces.append((a + i, a + j, b + j, b + i))
        self.mesh(mat, verts, faces, True)

    def sweep(self, mat, path, width, thick, lip=.06):
        """Bend a flat strip along an XZ path."""
        verts = []
        w, t = width / 2, thick / 2
        section = [(-w + lip, -t), (w - lip, -t), (w, -t + lip), (w, t - lip),
                   (w - lip, t), (-w + lip, t), (-w, t - lip), (-w, -t + lip)]
        for i, (x, z) in enumerate(path):
            ax, az = path[max(i - 1, 0)]
            bx, bz = path[min(i + 1, len(path) - 1)]
            size = ((bx - ax) ** 2 + (bz - az) ** 2) ** .5
            nx, nz = -(bz - az) / size, (bx - ax) / size
            verts.extend((x + nx * v, y, z + nz * v) for y, v in section)
        self.mesh(mat, verts, _bands(len(path), len(section)))

    def sweep_side(self, mat, path, y, width, height):
        """Flat bar beside the receiver, standing upright along an XZ path."""
        verts = []
        for x, z in path:
            verts.extend((x, y + a * width / 2, z + b * height / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
        self.mesh(mat, verts, _bands(len(path), 4))

    def grip(self, mat, top=2.8, end=-7.7, lean=.3, half=1.45, length=2.05, ribs=0):
        """Pistol grip for the authored right-hand pose around the origin."""
        middle = (top + end) / 2
        self.loft(mat, "z", [
            (end, lean * end, 0, length * .82, half * .78), (end + .35, lean * end, 0, length, half * .97),
            (middle - 1.3, lean * middle - .4, 0, length * .96, half), (middle + 1.1, lean * middle + .5, 0, length * .95, half * 1.02),
            (-.6, -.1, 0, length * 1.12, half), (top, .3, 0, length * 1.35, half * .95)], n=24, power=.72)
        for i in range(ribs):
            z = end + 1.3 + i * .78
            for s in (-1, 1):
                self.box("pad", (lean * z - .1, s * half * .99, z), (2.3, .14, .3), .05, rot=(0, -16, 0))

    def trigger(self, name, mat="blued", x=4.4):
        self.part(name, "trigger")
        self.sweep(mat, [(x, 2.9), (x + .1, 2.0), (x - .15, 1.35), (x - .1, .7), (x + .45, .1)], .75, .38)
        self.part(name, "root")

    def guard(self, mat="blued", start=1.9, end=7.4, low=-1.2, top=2.6):
        self.sweep(mat, [(start, top - 2.4), (start + .15, low + .5), (start + .8, low), (end - 1.5, low),
                         (end - .5, low + .55), (end - .1, low + 1.5), (end, top)], 1.35, .28)

    def curved_mag(self, name, mat, x, width, half, top, bottom, bend, ribs=2, base=None, trim=None):
        """Box magazine whose front leans forward by bend at the floor plate."""
        self.part(name, "magazine")
        steps = 9
        rings = []
        for i in range(steps + 1):
            t = i / steps
            rings.append((x + bend * t * t, top + (bottom - top) * t, 2 * bend * t / (top - bottom)))
        section = [(-1, -.7), (-.9, -1), (.9, -1), (1, -.7), (1, .7), (.9, 1), (-.9, 1), (-1, .7)]

        def skin(material, left, right, y0, y1, first, last):
            verts = []
            cx, rx = (left + right) / 2, (right - left) / 2
            cy, ry = (y0 + y1) / 2, (y1 - y0) / 2
            for px, pz, slope in rings[first:last + 1]:
                norm = (1 + slope * slope) ** .5
                for u, v in section:
                    along = cx + u * rx
                    verts.append((px + along / norm, cy + v * ry, pz + along * slope / norm))
            self.mesh(material, verts, _bands(last + 1 - first, 8), True)

        skin(mat, -width / 2, width / 2, -half, half, 0, steps)
        for s in (-1, 1):
            for i in range(ribs):
                at = -width / 2 + width * (i + 1) / (ribs + 1)
                skin(trim or mat, at - .3, at + .3, s * half - .1, s * half + .1, 1, steps - 1)
        px, pz, slope = rings[-1]
        self.box(base or mat, (px, 0, pz), (width + .5, 2 * half + .35, .5), .14, rot=(0, -degrees(atan(slope)), 0))
        self.part(name, "root")
