"""Snow shapes for the winter sets: caps on ledges, heaps, patches, drifts and icicles.
The snow textures are in frost.py.
Works on the Kit of Wawa/geometry.py. Metres, Z up. Shapes sink a little below their
base, so they can stand on uneven ground."""
from math import atan2, cos, floor, hypot, pi, sin, tau


def hashed(i, j, seed):
    n = (i*374761393+j*668265263+seed*1274126177) & 0xffffffff
    n = ((n ^ (n >> 13))*1103515245) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff)/32767.5-1


def bump(x, y, seed=0):
    """Smooth lattice noise between -1 and 1."""
    i, j = floor(x), floor(y)
    s, t = x-i, y-j
    s, t = s*s*(3-2*s), t*t*(3-2*t)
    a = hashed(i, j, seed)*(1-s)+hashed(i+1, j, seed)*s
    b = hashed(i, j+1, seed)*(1-s)+hashed(i+1, j+1, seed)*s
    return a*(1-t)+b*t


def rough(x, y, seed=0):
    return bump(x, y, seed)*.6+bump(x*2.1, y*2.1, seed+7)*.28+bump(x*4.7, y*4.7, seed+13)*.12


def mound(center, rx, ry, height, seed=0, ragged=.16, lump=.3, flat=1.0):
    """Height function of a round heap, with the outline factor for a direction."""
    x0, y0, z0 = center
    def edge(a):
        return 1+ragged*(bump(cos(a)*2.2+9, sin(a)*2.2+9, seed)+.5*bump(cos(a)*5, sin(a)*5, seed+3))
    def top(x, y):
        x, y = x-x0, y-y0
        r = hypot(x/rx, y/ry)/edge(atan2(y/ry, x/rx))
        if r >= .999:
            return z0-.06
        return z0+height*(.5+.5*cos(pi*r**flat))*(1+lump*rough(x*1.3, y*1.3, seed+5))
    return top, edge


def heap(g, center, rx, ry, height, seed=0, mat="snow", rings=9, segments=36, ragged=.16, lump=.3,
         flat=1.0, over=None):
    """A round heap. `over(x, y)` is a surface to lie on. Returns its own height function."""
    top, edge = mound(center, rx, ry, height, seed, ragged, lump, flat)
    x0, y0, _ = center
    rays = [(edge(tau*k/segments), tau*k/segments) for k in range(segments)]
    def spot(r, k):
        e, a = rays[k]
        x, y = x0+rx*r*e*cos(a), y0+ry*r*e*sin(a)
        return x, y, top(x, y)+(over(x, y) if over else 0)
    ring = None
    for i in range(1, rings+1):
        nxt = [spot((i/rings)**.8, k) for k in range(segments)]
        for k in range(segments):
            n = (k+1) % segments
            if ring is None:
                g.face(mat, (spot(0, 0), nxt[k], nxt[n]))
            else:
                g.face(mat, (ring[k], nxt[k], nxt[n], ring[n]))
        ring = nxt
    return top


def dusting(g, surface, x0, x1, y0, y1, amount=.5, thick=.07, seed=0, mat="snow", step=.12):
    """Patches of snow on a bumpy surface. More amount covers more of it."""
    nx, ny = max(2, round((x1-x0)/step)), max(2, round((y1-y0)/step))
    def spot(i, j):
        x, y = x0+(x1-x0)*i/nx, y0+(y1-y0)*j/ny
        x += step*.3*hashed(i, j, seed+21)
        y += step*.3*hashed(j, i, seed+22)
        z = surface(x, y)
        slope = hypot(surface(x+.08, y)-z, surface(x, y+.08)-z)/.08
        lie = amount*2-1+rough(x*1.1, y*1.1, seed)*1.5-max(0, slope-.45)*1.1
        return (x, y, z+thick*max(-1.1, min(1, lie*1.6))), lie
    grid = [[spot(i, j) for i in range(nx+1)] for j in range(ny+1)]
    for j in range(ny):
        for i in range(nx):
            cell = grid[j][i], grid[j][i+1], grid[j+1][i+1], grid[j+1][i]
            if max(c[1] for c in cell) > 0:
                g.face(mat, [c[0] for c in cell])


def cap(g, place, x0, x1, d0, d1, z, thick=.08, seed=0, mat="snow", step=.22, over=.02):
    """Snow lying on a ledge from x0 to x1, depth d0 to d1, on height z.
    `place(x, d, z)` turns wall coordinates into model coordinates."""
    span = x1-x0
    if span < .05:
        return
    n = max(6, round(span/step))
    mid, half = (d0+d1)/2, abs(d1-d0)/2+over
    shape = ((-1, -.012), (-1.02, .34), (-.74, .78), (-.25, 1), (.3, .97), (.77, .74), (1.02, .3), (1, -.012))
    rows = []
    for i in range(n+1):
        t = i/n
        # Closer rows at both ends, so the snow rounds off instead of folding.
        t += -sin(tau*t)/tau*.8
        x = x0+span*t
        taper = max(.25, min(1, min(t, 1-t)*span/.14)**.5)
        h = thick*taper*(1+.45*bump(x*2.3, z*3+mid, seed))
        w = half*(1+.05*bump(x*3.1+5, z, seed+2))
        rows.append([place(x, mid+w*d, z+(h*v if v > 0 else v)) for d, v in shape])
    faces = [(mat, rows[0]), (mat, rows[-1][::-1])]
    for a, b in zip(rows, rows[1:]):
        for k in range(len(shape)):
            m = (k+1) % len(shape)
            faces.append((mat, (a[k], b[k], b[m], a[m])))
    g.closed(faces)


def drift(g, place, x0, x1, depth, height, seed=0, mat="snow", step=.2):
    """Snow blown against a wall face. d=0 is the wall, positive is outward."""
    span = x1-x0
    n = max(3, round(span/step))
    prof = [(0, 1), (.07, .97), (.15, .87), (.25, .7), (.37, .5), (.5, .32), (.65, .17), (.82, .06), (1, 0)]
    rows = []
    for i in range(n+1):
        t = i/n
        x = x0+span*t
        ends = sin(pi*min(1, max(0, t)))**.8 if 0 < t < 1 else 0
        h = height*ends*(1+.42*rough(x*.8, 1.7, seed))
        w = depth*(.04+.96*ends)**.7*(1+.4*rough(x*.7, 8.3, seed+4)*ends)
        row = []
        for u, v in prof:
            z = h*v*(1+.3*bump(x*1.6, u*4, seed+1))
            row.append(place(x, u*w-(.02 if u == 0 else 0), z if 0 < u < 1 else (h if u == 0 else -.05)))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for k in range(len(prof)-1):
            g.face(mat, (a[k+1], b[k+1], b[k], a[k]))


def icicles(g, place, x0, x1, d, z, seed=0, longest=.45, gap=.09, mat="ice"):
    x, i = x0, 0
    while x < x1:
        s = abs(hashed(i, 3, seed))
        long = longest*(.2+.8*s*(.5+.5*bump(x*1.7, 2, seed)))
        r = .009+long*.036
        g.cyl(mat, place(x, d, z+.02), place(x, d, z-long*.35), r, 6, r*.62)
        g.cyl(mat, place(x, d, z-long*.35), place(x+.004*(s-.5), d, z-long), r*.62, 6, .0015)
        x += gap*(.5+1.2*abs(hashed(i, 9, seed)))
        i += 1
