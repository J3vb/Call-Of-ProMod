"""Yard cover modeled from the four supplied views. Units are metres.

The overhead view gives the roof of each prop. Projecting it back towards
the optical centre by z / 31 gives a first estimate of its footprint. Heights
are fitted to the tops and bases visible in the three oblique views.
"""
from math import ceil, cos, pi, sin, tau


def _side(i, width, depth):
    """Local coordinates along an edge, out from its face, then up."""
    dx, dy = ((1, 0), (0, 1), (-1, 0), (0, -1))[i]
    span, normal = (width, depth) if dx else (depth, width)

    def point(u, offset, z):
        x = dx*u + dy*(normal/2 + offset)
        y = dy*u - dx*(normal/2 + offset)
        return x, y, z

    return point, span


def _stud(g, pt, u, z, offset=0):
    g.cyl("wire", pt(u, offset-.003, z), pt(u, offset+.009, z), .014, 6, .011)


def _wire_panel(g, pt, half, z0, z1):
    """Clip the two families of diamond mesh wires against the inside frame."""
    pitch = .149
    for sign in (-1, 1):
        for i in range(-ceil(half/pitch), ceil((z1-z0+half)/pitch)):
            z = z0 + i*pitch
            a, b = max(-half, z0-z), min(half, z1-z)
            if b-a > .015:
                depth = -.049 + sign*.004
                g.cyl("metal", pt(sign*a, depth, z+a), pt(sign*b, depth, z+b), .005, 4)


def _flutes(g, pt, half, z0, z1, recess):
    """Stamped metal sheet. Fold the centre of each rib inwards."""
    count = max(6, round(2*half/.175))
    for j in range(count):
        left = -half + j*(2*half/count)
        ridge = ((0, 0), (.69, 0), (.79, .027), (.92, .027), (1, 0))
        for k, ((a, da), (b, db)) in enumerate(zip(ridge, ridge[1:])):
            a = left + a*(2*half/count)
            b = left + b*(2*half/count)
            g.face("wire" if k == 2 else "olive",
                   [pt(a, -recess-da, z0), pt(b, -recess-db, z0),
                    pt(b, -recess-db, z1), pt(a, -recess-da, z1)])


def _metal(g, size, *, open_top=False, mesh_sides=(), brace=False, framed=True):
    w, d, h = size
    border = .124 if framed else .048
    for i in range(4):
        pt, span = _side(i, w, d)
        half = span/2 - border
        yaw = i*90
        g.box("olive", pt(-half-border/2, -border/2, h/2), (border, border, h), yaw)
        for z in (border/2, h-border/2):
            g.box("olive", pt(0, -border/2, z), (2*half, border, border), yaw)
            for u in (-half+.039, half-.039):
                _stud(g, pt, u, z)
        if i in mesh_sides:
            _wire_panel(g, pt, half+.005, border-.005, h-border+.005)
            if len(mesh_sides) == 4:
                # Set the inner bars just behind the diamond mesh.
                bars = round(2*half/.19)
                for j in range(1, bars):
                    g.box("olive", pt(half*(2*j/bars-1), -.11, h/2),
                          (.029, .028, h-2*border), yaw)
            if brace and i == 0:
                # Angle iron passes behind the mesh, from upper left to lower right.
                for off in (-.078, -.118):
                    g.face("olive", [pt(-half, off, h-border-.12), pt(half, off, border),
                                     pt(half, off, border+.12), pt(-half, off, h-border)])
                for delta in (0, .12):
                    g.face("olive", [pt(-half, -.078, h-border-.12+delta),
                                     pt(-half, -.118, h-border-.12+delta),
                                     pt(half, -.118, border+delta), pt(half, -.078, border+delta)])
        else:
            _flutes(g, pt, half, border, h-border, .04 if framed else .009)
        if framed and (mesh_sides or open_top) and i != 0:
            g.box("olive", pt(0, -.09, h/2), (2*half, .055, .074), yaw)

    inside_x, inside_y = w-2*border, d-2*border
    g.box("wire", (0, 0, border*.55), (inside_x, inside_y, border*.9))
    if not open_top:
        g.box("olive", (0, 0, h-.042), (inside_x, inside_y, .07))
        n = round(inside_x/.17)
        step = inside_x/n
        for j in range(n):
            x = -inside_x/2 + step*(j+.5)
            g.box("olive", (x, 0, h-.001), (step-.038, inside_y-.037, .016))


def _under_cover(size):
    # Reserve 55 mm below the roof plane for the raised ribs and sagging sheet.
    # The collision height remains at the finished top of the bundle.
    w, d, h = size
    return w, d, h-.055


def _canopy(g, size, drop, seed):
    """Draped vinyl with a tensioned top, slack corners and a rolled hem."""
    w, d, h = size
    w, d = w+.052, d+.052
    count = 30

    def top(x, y):
        slack = (1-x*x)*(1-y*y)
        z = h + .011*slack*(sin(x*15+y*6+seed) + sin(y*19-x*8)) - .015*slack
        return x*w/2, y*d/2, z

    # Exact sign symmetry welds the roof to the two reverse-wound sides.
    steps = [(2*i-count)/count for i in range(count+1)]
    for x, u in zip(steps, steps[1:]):
        for y, v in zip(steps, steps[1:]):
            g.face("tarp", [top(x, y), top(u, y), top(u, v), top(x, v)])

    for i in range(4):
        pt, span = _side(i, w, d)
        phase = seed + i*1.76

        def cloth(u, t):
            # Adjacent edges share their corner positions and hanging depth.
            slack = 1-u*u
            length = drop*(1-.184*slack+.024*slack*sin(phase+2*u))
            z = h - t*length
            sag = t*(1-t)*slack
            crease = sin(27*t+1.6*u+2*u*u+phase) + .43*sin(48*t-4*u+phase)
            pleat = sin(23*u + 3*t + phase) * u*u
            offset = .053*sag*crease + .060*slack*t*pleat + .021*slack*sin(pi*t)
            return pt(u*(span/2+.011*t), offset + .011*t, z)

        rows = 24
        for u, v in zip(steps, steps[1:]):
            for k in range(rows):
                t, b = k/rows, (k+1)/rows
                coords = [cloth(u, t), cloth(u, b), cloth(v, b), cloth(v, t)]
                # Use cloth space for the folds, even where the sheet turns.
                g.face("tarp", coords, [((s+1)*span/5.4, 1-q*drop/2.7)
                                        for s, q in ((u,t), (u,b), (v,b), (v,t))])
            g.cyl("tarp", cloth(u, 1), cloth(v, 1), .011, 5)
        g.cyl("tarp", cloth(-1, 0), cloth(1, 0), .008, 5)
        for u in (-.91, 0, .91):
            # Small punched eyelets in the lower seam.
            x, y, z = cloth(u, 1)
            normal = ((0,-1), (1,0), (0,1), (-1,0))[i]
            def at(dist):
                return (x+normal[0]*dist, y+normal[1]*dist, z+.03)
            g.cyl("metal", at(-.012), at(.008), .018, 8)
            g.cyl("wire", at(.008), at(.009), .010, 8)


def _stamp(g, pt, x, z, radius):
    petals = [(x+sin(tau*i/10)*radius*r, z+cos(tau*i/10)*radius*r)
              for i, r in enumerate([1, .41]*5)]
    for j, (u, v) in enumerate(petals):
        a, b = petals[j-1]
        g.face("stencil", [pt(x, .002, z), pt(u, .002, v), pt(a, .002, b)])


def _wood(g, size, *, framed=True, star=True, origin=(0, 0, 0)):
    """Tongue-and-groove pine sides with worn cleats, nail heads and stamps."""
    w, d, h = size
    ox, oy, oz = origin
    edge = .109 if framed else .022
    g.box("wood_dark", (ox, oy, oz+(h-.064)/2), (w-.042, d-.042, h-.064))
    for i in range(4):
        point, width = _side(i, w, d)
        def pt(u, off, z):
            x, y, z = point(u, off, z)
            return ox+x, oy+y, oz+z
        yaw = 90*i
        space = width-2*edge
        n = round(space/.242)
        for j in range(n):
            pos = space*((j+.5)/n-.5)
            mat = "pine" if (j+i)%5 != 0 else "wood"
            g.box(mat, pt(pos, -.015, h/2), (space/n-.004, .03, h-2*edge), yaw)
        g.box("wood", pt(-(width-edge)/2, -edge/2, h/2), (edge, edge, h), yaw)
        for side in (-1, 1):
            u = side*(width-edge)/2
            if framed:
                for z in (edge+.047, h-edge-.047):
                    _stud(g, pt, u, z)
            z = edge/2 if side == -1 else h-edge/2
            g.box("wood" if framed else "pine", pt(0, -edge/2, z), (width-edge*2, edge, edge), yaw)
            if framed:
                for u in (-width/2+edge+.07, width/2-edge-.07):
                    _stud(g, pt, u, z)
        if star and i in (0, 3 if framed else 1):
            _stamp(g, pt, -.11*width, .27*h, .118*h)
        elif framed:
            for j in range(9):
                u = width*.14
                z = h*(.4+.018*j)
                g.box("wood_dark", pt(u, .001, z), ((.035+.014*(j%3))*width, .002, .012), yaw)
        elif i % 2:
            # Paired stencilled handling arrows.
            for u in (-.058, .058):
                g.box("stencil", pt(u, .001, .24), (.026, .002, .094), yaw)
                g.face("stencil", [pt(u-.04,.002,.287), pt(u+.04,.002,.287), pt(u,.002,.34)])
    count = round((w-2*edge)/.247)
    span = (w-2*edge)/count
    for j in range(count):
        x = ox+span*(j-(count-1)/2)
        g.box("pine", (x, oy, oz+h-(.055 if framed else .014)), (span-.004, d-2*edge, .028))


def _bundle(g):
    """A small dropped canvas bundle. It should not catch a player capsule."""
    g.asset("CanvasBundle", (-.62, -4.55, 0), 24)
    for j in (-1, 1):
        x, y = j*.099, j*.025
        g.ball("olive", (x, y, .069), (.123, .085, .072), 12)
        for k in (-1, 1):
            g.cyl("wood_dark", (x+k*.059, y, .071), (x+k*.041, y, .071), .085, 10)
    for i in range(3):
        g.tube("olive", [(-.156, -.08, .069+i*.015), (-.197, -.116, .111+i*.015),
                         (-.151, -.097, .165+i*.015), (-.082, -.060, .113+i*.015)], .013, 6)


def build(g):
    g.mat("pine", "#b79972", "wood", 1.65)
    g.mat("stencil", "#893f30", "metal", .65)

    def place(name, x, y, size, yaw=0):
        g.asset(name, (x, y, 0), yaw)
        g.collider((0, 0, size[2]/2), size)
        return size

    # North wall. The two open containers each have a visible wooden insert.
    size = place("OpenBin", -1.87, 9.84, (1.84, 1.97, 1.34))
    _metal(g, size, open_top=True)
    _wood(g, (1.34, 1.42, .94), framed=False, star=False, origin=(0, 0, .124))
    size = place("WireCage", 2.14, 9.30, (1.86, 2.0, 1.18))
    _metal(g, size, mesh_sides=(0, 1, 2, 3), brace=True)
    size = place("TallCage", 7.47, 8.94, (1.85, 2.0, 1.90))
    _metal(g, size, mesh_sides=(0,), brace=True)
    for x in (-.346, .346):
        _wood(g, (.672, 1.18, .64), star=False, origin=(x, 0, .124))

    # Central cover and its adjacent low crate.
    size = place("DrapedStack", .48, 1.29, (2.96, 3.19, 2.89), -30)
    _metal(g, _under_cover(size), framed=False)
    _canopy(g, size, 1.83, .78)
    size = place("PineStep", 1.73, 3.50, (1.20, 1.30, 1.10))
    _wood(g, size, framed=False)

    # Flanks. The shallow blue stack tucks against the east steel bin.
    size = place("CoveredBin", -7.02, 5.31, (1.91, 2.12, 1.34), -16)
    _metal(g, _under_cover(size), framed=False)
    _canopy(g, size, .91, 1.91)
    size = place("CoveredPallet", 6.54, 2.76, (1.68, 1.83, .94))
    _wood(g, _under_cover(size), framed=False, star=False)
    _canopy(g, size, .89, .21)
    size = place("SteelBin", 7.11, .75, (1.84, 2.04, 1.44))
    _metal(g, size, framed=False)
    size = place("SlattedCage", -5.34, -.45, (1.94, 2.03, 1.14))
    _metal(g, size, mesh_sides=(0, 1, 2, 3))

    # South row, ending against the street fence.
    size = place("SteelSkip", -8.71, -5.21, (1.89, 2.09, 1.74))
    _metal(g, size)
    size = place("CoveredCage", -3.31, -8.05, (1.87, 2.16, 1.68))
    _metal(g, _under_cover(size), mesh_sides=(0, 1, 2, 3), brace=True)
    _canopy(g, size, 1.05, 2.78)
    size = place("PineCrate", 4.73, -8.09, (1.84, 2.05, 1.48))
    _wood(g, size)
    size = place("FreightBox", 10.97, -8.68, (1.91, 2.12, 2.12))
    _wood(g, size, framed=False, star=False)
    _bundle(g)
