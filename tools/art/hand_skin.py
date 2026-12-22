"""Sculpt the bare or gloved hand of digits.py as one closed, evenly meshed skin.

The shape is a blend of simple volumes at the rest pose. Fingers join the palm through real webs,
so an opened or closed hand has no seams.
"""

from collections import Counter
from functools import lru_cache

import bmesh
import bpy
import numpy as np

import digits
from digits import DIGITS, FINGERS, LENGTH, RADIUS, REST

# Forearm: distance from the wrist, half its width and half its depth.
ARM = np.array(((0, 2.62, 1.68), (3, 2.7, 1.8), (6, 2.98, 2.15), (9, 3.4, 2.7), (13, 4., 3.4), (17, 4.5, 4.), (21, 4.9, 4.45),
                (25, 5.12, 4.7), (29, 5.1, 4.75), (34, 4.9, 4.6))).T
LEAVES = 4  # Bones that may share one vertex.


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bell(x, at, width):
    return np.exp(-((x - at) / width) ** 2)


def _add(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k / 4


def _limb(p, a, b, ra, rb):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab, ap = b - a, p - a
    t = np.clip(ap @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(ap - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)


def _ball(p, c, r):
    return np.linalg.norm(p - c, axis=-1) - r


def _slab(p, c, frame, size, r):
    """Rounded box in its own axes."""
    q = np.abs((p - c) @ frame) - (np.asarray(size) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


class Hand:
    """Volumes, weights and colour of one hand at rest, in the hand frame."""

    def __init__(self, side, elbow, more=0., reach=8.5):
        self.side, self.more, self.reach = side, more, reach
        self.arm = digits.unit((digits.WRIST[side] - np.asarray(elbow, float)) @ digits.BASIS[side])
        self.chain = {d: digits.chain(d, REST[d]) for d in DIGITS}

    def digit(self, p, name):
        j, way, pad, _ = self.chain[name]
        r, m, thumb = RADIUS[name], self.more, name == "thumb"
        d = None
        # Slightly waisted bones between wider joints.
        widths = ((1.18, 1.0), (.99, .97), (.95, .8)) if thumb else ((1.04, .98), (.95, .92), (.88, .74))
        for i in range(3):
            end = j[i + 1] - way[i] * (r * .74 if i == 2 else 0)
            e = _limb(p, j[i], end, widths[i][0] * r + m, widths[i][1] * r + m)
            d = e if d is None else _add(d, e, .25)
        for i in (1, 2):
            back = digits.unit(-pad[i - 1] - pad[i])
            d = _add(d, _ball(p, j[i] + back * .16 * r, .87 * r + m), .3)
        # Flesh on the inside between the creases.
        for i in range(0 if not thumb else 1, 3):
            at = j[i] + way[i] * LENGTH[name][i] * (.55 if i < 2 else .52)
            d = _add(d, _ball(p, at + pad[i] * .3 * r, .76 * r + m), .5)
        # Broad, rounded fingertip.
        across = np.cross(way[2], pad[2])
        tip = j[3] - way[2] * .78 * r
        for s in (-1, 1):
            d = _add(d, _ball(p, tip + across * s * .2 * r - pad[2] * .02 * r, .7 * r + m), .35)
        if not m:
            # Folds on the inside of each joint and two shallow wrinkles across the back.
            for i in (1, 2):
                axis = digits.unit(way[i - 1] + way[i])
                inner = digits.unit(pad[i - 1] + pad[i])
                v = p - j[i]
                along, out = v @ axis, v @ inner
                near = step(np.linalg.norm(v, axis=-1), 1.9 * r, 1.1 * r)
                d = d + near * .075 * bell(along, 0, .11) * step(out, .1, .6 * r)
                for w in (-.2, .12):
                    d = d + near * .035 * bell(along, w, .07) * step(-out, .3 * r, .8 * r)
        return d

    def forearm(self, p):
        """Flat above the wrist, round and muscular toward the elbow. Ends in a plane under the sleeve."""
        arm = self.arm
        wide = np.array((0, 1., 0)) - arm * arm[1]
        wide /= np.linalg.norm(wide)
        deep = np.cross(arm, wide)
        back, u, v = -(p @ arm), p @ wide, p @ deep
        a, b = (np.interp(back, ARM[0], row) + self.more for row in ARM[1:])
        bend = np.arctan2(v, u)
        belly = .4 * np.exp(-((back - 24) / 7) ** 2) * np.maximum(0, np.cos(bend - .7)) ** 2
        size = np.sqrt((u / a) ** 2 + (v / b) ** 2)
        d = (size - 1) * np.minimum(a, b) - belly
        return np.maximum(np.maximum(d, back - self.reach), -back - 1.2)

    def palm(self, p):
        m, c = self.more, self.chain
        arm = self.arm
        d = self.forearm(p)
        # Carpus, then one ray for each finger inside a common back of the hand.
        d = _add(d, _slab(p, np.array((1.5, 0, .05)), np.eye(3), (2.2, 2.65 + m, 1.45 + m), 1.2), 1.5)
        for name in FINGERS:
            k = c[name][0][0]
            root = np.array((1.6, k[1] * .55, -.05))
            d = _add(d, _limb(p, root, k + np.array((-.35, 0, .12)), 1.25 + m, RADIUS[name] * 1.05 + m), .9)
        # Flesh below the finger roots, the heel and the ball of the thumb.
        k = {n: c[n][0][0] for n in FINGERS}
        for a, b in zip(FINGERS, FINGERS[1:]):
            mid = (k[a] + k[b]) / 2
            d = _add(d, _ball(p, mid + np.array((-.55, 0, .5)), .92 + m), .8)
        d = _add(d, _limb(p, np.array((1.3, -1.7, .75)), k["pinky"] + np.array((-1.6, .05, .55)), 1.35 + m, 1.05 + m), 1.1)
        t = c["thumb"][0]
        d = _add(d, _limb(p, np.array((1.5, 1.35, .75)), t[1] - c["thumb"][1][0] * .3, 1.45 + m, 1.12 + m), 1.2)
        d = _add(d, _ball(p, t[0] + (t[1] - t[0]) * .42 + c["thumb"][2][0] * .55, 1.42 + m), 1.2)
        # Skin between thumb and index, a thin fold that hangs from both bones.
        for u, v in ((.25, .3), (.45, .52), (.62, .7)):
            a = t[0] + (t[1] - t[0]) * (.25 + u)
            b = np.array((1.6, 1.4, 0)) + (k["index"] - np.array((1.6, 1.4, 0))) * (.2 + .85 * v)
            d = _add(d, _limb(p, a, b, .62 + m, .75 + m), 1.0)
        if not m:
            for name in FINGERS:
                q = k[name]
                d = _add(d, _limb(p, np.array((2.4, q[1] * .4, -1.3)), q + np.array((-.5, 0, -.74)), .1, .17), .55)
            # Knob of the ulna on the back of the wrist.
            d = _add(d, _ball(p, -arm * .9 + np.array((0, -1.75, -.95)), .72), .8)
            for a, b in (((8.0, 2.9, 1.2), (5.0, -.9, 1.6)), ((7.2, -3.3, 1.2), (6.1, 1.2, 1.6)), ((6.2, 2.9, 1.5), (1.9, .3, 1.9))):
                a, b = np.array(a), np.array(b)
                d = d + .06 * step(_limb(p * (1, 1, .35), a * (1, 1, .35), b * (1, 1, .35), 0, 0), .32, 0) * step(p[..., 2], .7, 1.2)
        return d

    def field(self, p):
        base = self.palm(p)
        d = base
        for name in FINGERS:
            j, way = self.chain[name][:2]
            d = np.minimum(d, _add(base, self.digit(p, name), .55))
            back = np.array((-.02, 0, -1.))
            d = _add(d, _ball(p, j[0] + back * .22, RADIUS[name] * .88 + self.more), .45)
        for a, b in zip(FINGERS, FINGERS[1:]):
            p1 = self.chain[a][0][0] + self.chain[a][1][0] * LENGTH[a][0] * .3
            p2 = self.chain[b][0][0] + self.chain[b][1][0] * LENGTH[b][0] * .3
            d = _add(d, _limb(p, p1, p2, .5 + self.more, .5 + self.more), .45)
            # Fill the pit between two knuckles.
            q1, q2 = (self.chain[n][0][0] + np.array((.15, 0, -.12)) for n in (a, b))
            d = _add(d, _limb(p, q1, q2, .62 + self.more, .62 + self.more), .7)
        return np.minimum(d, _add(base, self.digit(p, "thumb"), 1.1))

    def weights(self, points):
        """Rows of bone weights. Joints bend across a soft zone on the plane that halves them."""
        p = np.asarray(points, float)
        lower, hand = "lowerarm_" + self.side, "hand_" + self.side
        reach = np.stack([np.min([_limb(p, a, b, 0, 0) for a, b in zip(self.chain[d][0], self.chain[d][0][1:])], 0) / RADIUS[d]
                          for d in DIGITS])
        share = np.exp(-(reach - reach.min(0)) / .14)
        share /= share.sum(0)
        table = {}
        used = np.zeros(len(p))
        for d, s in zip(DIGITS, share):
            j, way = self.chain[d][:2]
            r, t = RADIUS[d], []
            for i in range(3):
                before = way[i - 1] if i else (np.array((1., 0, 0)) if d != "thumb" else way[0])
                axis = digits.unit(before + way[i])
                half = (1.15, .82, .74)[i] * r if d != "thumb" else (1.9, 1.05, .82)[i] * r
                t.append(step((p - j[i]) @ axis, -half, half))
            if d == "thumb":
                t[0] = t[0] * step(reach[0] * r, 3.0, 1.1)
            chain = [t[0] * (1 - t[1]), t[0] * t[1] * (1 - t[2]), t[0] * t[1] * t[2]]
            for name, w in zip(digits.names(d, self.side), chain):
                table[name] = w * s
                used = used + w * s
        along = step(p @ digits.unit(self.arm + (1, 0, 0)), -2.6, 1.9)
        table[hand] = np.maximum(0, 1 - used) * along
        table[lower] = np.maximum(0, 1 - used) * (1 - along)
        keys = list(table)
        w = np.stack([table[k] for k in keys], 1)
        w[w < np.sort(w, 1)[:, -LEAVES][:, None]] = 0
        w[w < .01] = 0
        w /= w.sum(1, keepdims=True)
        return [{keys[i]: float(x) for i, x in enumerate(row) if x > 0} for row in w]

    def nail(self, name):
        """Thin curved plate on the last bone."""
        j, way, pad, _ = self.chain[name]
        r, axis, back = RADIUS[name], way[2], -pad[2]
        across = np.cross(axis, back)
        end = LENGTH[name][2]
        start, stop = end - 1.5 * r, end - .07 * r
        n, m = 5, 6
        rows, along = [], []
        for lift in (.075, -.14):
            for i in range(n):
                t = i / (n - 1)
                for k in range(m):
                    a = 2 * k / (m - 1) - 1
                    u = start + (stop - start) * (t + (.2 * a * a if i == 0 else -.12 * a * a if i == n - 1 else 0))
                    ray = back * np.cos(a * .82) + across * np.sin(a * .82)
                    base, size = j[2] + axis * u, 1.7 * r
                    for _ in range(24):
                        size -= .9 * float(self.digit((base + ray * size)[None], name)[0])
                    size = max(size, .5 * r)
                    rows.append(base + ray * (size + lift - (.06 if lift > 0 and (abs(a) > .9 or i in (0, n - 1)) else 0)))
                    along.append(t)
        faces, size = [], n * m
        for i in range(n - 1):
            for k in range(m - 1):
                a = i * m + k
                faces += [(a, a + 1, a + m + 1, a + m), (size + a, size + a + m, size + a + m + 1, size + a + 1)]
        rim = [*range(m), *(i * m + m - 1 for i in range(1, n)), *((n - 1) * m + k for k in range(m - 2, -1, -1)),
               *(i * m for i in range(n - 2, 0, -1))]
        faces += [(a, a + size, b + size, b) for a, b in zip(rim, rim[1:] + rim[:1])]
        return np.array(rows), faces, along

    def cover(self, start, stop, out, wide, lift, field, rows=4, columns=4):
        """Thin closed patch over the skin of field along a line. wide is half its angle at each end in radians."""
        start, stop = np.asarray(start, float), np.asarray(stop, float)
        axis = digits.unit(stop - start)
        out = digits.unit(out - (out @ axis) * axis)
        across = np.cross(axis, out)
        ray, base, rise = [], [], []
        for i in range(rows):
            t = 2 * i / (rows - 1) - 1
            half = wide * (1 - .22 * t ** 4)
            for k in range(columns):
                u = 2 * k / (columns - 1) - 1
                a = half * u
                ray.append(out * np.cos(a) + across * np.sin(a))
                base.append(start + (stop - start) * (t + 1) / 2)
                rise.append(lift * (1 - .75 * max(abs(t) ** 6, abs(u) ** 6)))
        ray, base, rise = np.array(ray), np.array(base), np.array(rise)[:, None]
        size = np.full(len(ray), 3.2)
        for _ in range(30):
            size -= .85 * field(base + ray * size[:, None])
        skin = base + ray * size[:, None]
        points = np.concatenate((skin + ray * rise, skin - ray * .16))
        n, m, size = rows, columns, rows * columns
        faces = []
        for i in range(n - 1):
            for k in range(m - 1):
                a = i * m + k
                faces += [(a, a + 1, a + m + 1, a + m), (size + a, size + a + m, size + a + m + 1, size + a + 1)]
        rim = [*range(m), *(i * m + m - 1 for i in range(1, n)), *((n - 1) * m + k for k in range(m - 2, -1, -1)),
               *(i * m for i in range(n - 2, 0, -1))]
        return points, faces + [(a, a + size, b + size, b) for a, b in zip(rim, rim[1:] + rim[:1])]

    def guards(self):
        """Pads on the back of a glove, over the knuckles and the first two bones of each finger."""
        for name in FINGERS:
            j, way, pad, _ = self.chain[name]
            yield self.cover(j[0] - way[0] * 1.15, j[0] + way[0] * .75, np.array((0, 0, -1.)), .62, .24, self.field)
            for i, (a, b) in enumerate(((.42, .8), (.3, .72))):
                size = LENGTH[name][i]
                yield self.cover(j[i] + way[i] * size * a, j[i] + way[i] * size * b, -pad[i], .85, .13,
                                 lambda p, n=name: self.digit(p, n))

    def shade(self, p, tone):
        """Red knuckles and tips, dark folds, pale palm and a few veins."""
        out = np.ones((len(p), 1)) * tone
        for name in DIGITS:
            j, way, pad, _ = self.chain[name]
            r = RADIUS[name]
            for i in range(0 if name != "thumb" else 1, 3):
                v = p - j[i]
                near = np.exp(-(np.linalg.norm(v, axis=1) / (1.25 * r)) ** 4)
                out = out * (1 - (near * step(-v @ pad[i], .1 * r, .8 * r))[:, None] * (.08, .26, .30))
                out = out * (1 - (near * bell(v @ way[i], 0, .22) * step(v @ pad[i], .1 * r, .7 * r))[:, None] * (.28, .40, .44))
            tip = np.exp(-(np.linalg.norm(p - j[3] + way[2] * .5 * r, axis=1) / r) ** 2)
            out = out * (1 - tip[:, None] * (.0, .14, .14))
        inside = step(p[:, 2], .2, 1.4) * step(p[:, 0], -.5, 1.5) * step(p[:, 0], 9.5, 8.0)
        out = out * (1 + inside[:, None] * (.07, -.02, -.02))
        wave = np.sin(1.9 * p[:, 1] + .8 * np.sin(.9 * p[:, 0]))
        vein = bell(wave, 0, .16) * step(-p[:, 2], .6, 1.2) * step(p[:, 0], -2, 1) * step(p[:, 0], 8, 6)
        return out * (1 - vein[:, None] * (.09, .02, -.02))


def _net(field, low, high, cell):
    """Surface nets: one vertex per crossed cell and one quad per crossed edge."""
    # Measure every fourth point first and refine only close to the skin.
    axes = [a + cell * np.arange(4 * int(np.ceil((b - a) / cell / 4)) + 1) for a, b in zip(low, high)]
    spots = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
    rough = field(spots[::4, ::4, ::4])
    pick = [np.minimum((np.arange(len(a)) + 2) // 4, n - 1) for a, n in zip(axes, rough.shape)]
    d = rough[np.ix_(*pick)]
    near = np.abs(d) < 7 * cell
    d[near] = field(spots[near])
    # Two skins that touch along one edge would leave an open seam. Close the diagonal gap between them.
    for _ in range(20):
        solid, loose = d < 0, 0
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            corner = {}
            for u, v in ((0, 0), (0, 1), (1, 0), (1, 1)):
                cut = [slice(None)] * 3
                cut[i], cut[j] = slice(u, d.shape[i] - 1 + u), slice(v, d.shape[j] - 1 + v)
                corner[u, v] = tuple(cut)
            a, b, c, e = (solid[corner[key]] for key in ((0, 0), (0, 1), (1, 0), (1, 1)))
            cross = (a == e) & (b == c) & (a != b)
            loose += cross.sum()
            for cut in corner.values():
                part = d[cut]
                part[cross & (part >= 0)] = -.02 * cell
        if not loose:
            break
    solid = d < 0
    shape = tuple(n - 1 for n in d.shape)
    total, count = np.zeros((*shape, 3)), np.zeros(shape)
    for a in np.ndindex(2, 2, 2):
        for k in range(3):
            if a[k]:
                continue
            b = list(a)
            b[k] = 1
            p, q = (d[tuple(slice(c[i], c[i] + shape[i]) for i in range(3))] for c in (a, b))
            cross = (p < 0) != (q < 0)
            t = np.where(cross, p / np.where(cross, p - q, 1), 0)
            for i in range(3):
                total[..., i] += cross * (a[i] + (t if i == k else 0))
            count += cross
    live = count > 0
    index = np.full(shape, -1)
    index[live] = np.arange(live.sum())
    verts = np.array([ax[0] for ax in axes]) + cell * (np.argwhere(live) + total[live] / count[live][:, None])
    faces = []
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        a, b = [slice(None)] * 3, [slice(None)] * 3
        a[k], b[k] = slice(0, -1), slice(1, None)
        for e in np.argwhere(solid[tuple(a)] != solid[tuple(b)]):
            quad = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                c = e.copy()
                c[i] -= u
                c[j] -= v
                quad.append(int(index[tuple(c)]))
            faces.append(quad if solid[tuple(e)] else quad[::-1])
    return verts, faces


def _settle(field, p, rounds, h=.03):
    for _ in range(rounds):
        g = np.stack([field(p + h * e) - field(p - h * e) for e in np.eye(3)], 1)
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6)
        p = p - .7 * field(p)[:, None] * g
    return p


def _thin(verts, faces, triangles, field):
    data = bpy.data.meshes.new("Hand")
    data.from_pydata(verts.tolist(), [], faces)
    obj = bpy.data.objects.new("Hand", data)
    bpy.context.collection.objects.link(obj)
    obj.modifiers.new("Thin", "DECIMATE").ratio = triangles / (2 * len(faces))
    done = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm = bmesh.new()
    bm.from_mesh(done)
    closed = all(e.is_manifold for e in bm.edges)
    bm.free()
    p, faces = np.array([v.co for v in done.vertices]), [tuple(f.vertices) for f in done.polygons]
    bpy.data.objects.remove(obj)
    for mesh in (data, done):
        bpy.data.meshes.remove(mesh)
    return _settle(field, p, 2), faces, closed


@lru_cache
def sculpt(side, elbow, more=0., reach=8.5, triangles=4700, cell=.16):
    """Hand, points in rig space, faces and the points in the hand frame."""
    hand = Hand(side, elbow, more, reach)
    triangles += int(36 * (reach - 8.5))
    spots = np.concatenate([hand.chain[d][0] for d in DIGITS] + [-hand.arm[None] * reach])
    low, high = spots.min(0) - 3.4 - .08 * reach, spots.max(0) + 3.4 + .08 * reach
    # Where two folds just touch, a shifted grid settles the doubt.
    for trial in range(24):
        shift = np.array((.037, .023, .051)) * trial % cell
        verts, faces = _net(hand.field, low - shift, high, cell * (1 - .006 * trial))
        edges = Counter(tuple(sorted(e)) for f in faces for e in zip(f, f[1:] + f[:1]))
        if set(edges.values()) != {2}:
            continue
        points, slim, closed = _thin(verts, faces, triangles, hand.field)
        if closed:
            break
    else:
        raise ValueError(f"The {side} hand is not closed")
    if side == "r":
        slim = [f[::-1] for f in slim]
    return hand, digits.to_rig(side, points), slim, points
