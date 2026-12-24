"""Winter and brick surfaces of the set. Every other surface comes from the Wawa generator."""
import zlib

import numpy as np

import surfaces

OWN = {"snow": 1024, "trodden": 2048, "masonry": 2048, "slates": 1024, "lumps": 1024, "setts": 1024}


def create(folder, name, spec):
    color, kind, scale = spec
    if kind not in OWN:
        return surfaces.create(folder, name, spec)
    n = OWN[kind]
    rng = np.random.default_rng(zlib.crc32(repr(spec).encode()))
    v = np.arange(n, dtype="f")/n
    x, y = v[None, :], v[:, None]

    def noise(cols, rows=None):
        rows = rows or cols
        table = rng.standard_normal((rows, cols), dtype=np.float32)

        def weights(k):
            p = v*k
            i = p.astype(np.int32)
            t = p-i
            return i, (i+1) % k, t*t*(3-2*t)
        i, j, t = weights(cols)
        p, q, u = weights(rows)
        strip = table[:, i]*(1-t)+table[:, j]*t
        return strip[p]*(1-u[:, None])+strip[q]*u[:, None]

    def clip(a):
        return np.clip(a, 0, 1)

    def cells(count, wobble=.03):
        """Distance to the nearest and second jittered centre, plus a value per cell."""
        a = x*count+wobble*noise(count*4)
        b = y*count+wobble*noise(count*4)
        ia, ib = np.floor(a).astype("i"), np.floor(b).astype("i")
        spots = rng.random((count, count, 2), dtype=np.float32)*.8+.1
        shade = rng.standard_normal((count, count), dtype=np.float32)
        near = np.full((n, n), 9, "f")
        second, value = near.copy(), np.zeros((n, n), "f")
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                s = spots[(ia+i) % count, (ib+j) % count]
                d = np.hypot(ia+i+s[..., 0]-a, ib+j+s[..., 1]-b)
                closer = d < near
                second = np.where(closer, near, np.minimum(second, d))
                value = np.where(closer, shade[(ia+i) % count, (ib+j) % count], value)
                near = np.minimum(near, d)
        return near, second, value

    base = np.array(list(bytes.fromhex(color.lstrip("#"))), dtype="f")
    grain = rng.standard_normal((n, n), dtype=np.float32)
    clouds = sum(noise(2**i)*.72**(i-2) for i in range(2, 9))
    fine = noise(n//4)*.6+.5*grain
    tint = np.zeros((n, n, 3), "f")
    strength = .4
    if kind == "snow":
        crust = noise(38, 26)*.6+noise(90, 70)*.35
        sparkle = clip((noise(n//2)-2.1)*2)
        value = clouds*2.1+crust*1.4+fine*1.3+sparkle*9
        tint += (clip(-clouds*.4)[..., None])*np.array([-7, -3, 2])
        height = clouds*.5+crust*.4+fine*.09
        strength = .3
    elif kind == "trodden":
        mud = clip(clouds*.33+noise(9)*.2+noise(70)*.13+noise(230)*.12+.34)
        near, second, _ = cells(74, .1)
        prints = clip(1-near*2.4)*clip(noise(20)*.8+.5)
        soot = clip((noise(400)+.4*grain-1.35)*1.8)
        value = fine*4.2+clouds*2.5-prints*13-soot*38
        dark = np.array([68, 64, 62], "f")-base
        tint += (mud**1.6*.8)[..., None]*dark
        height = -prints*.9-mud*.55+fine*.15+noise(150)*.25
        strength = .6
    elif kind == "masonry":
        rows, cols = 42, 14
        r = y*rows+.03*noise(90)
        row = np.floor(r)
        c = x*cols+.5*(row % 2)+.015*noise(120)
        gap = np.minimum(abs(c-np.rint(c))*3, abs(r-np.rint(r)))
        mortar = clip((.105-gap)*16)
        table = rng.standard_normal((rows, cols, 2), dtype=np.float32)
        pick = table[row.astype("i") % rows, np.floor(c).astype("i") % cols]
        burnt = clip(pick[..., 1]-1.1)
        stain = clip(noise(12, 3)*.45+clouds*.35-.28)
        value = (pick[..., 0]*10+fine*5-burnt*26)*(1-mortar)+clouds*4-stain*22
        tint += pick[..., 1:2]*np.array([5, 0, -3])*(1-mortar[..., None])
        tint += mortar[..., None]*(np.array([141, 134, 124])-base)*.62
        height = -mortar*.9+fine*.16+pick[..., 0]*.12
        strength = .62
    elif kind == "slates":
        rows, cols = 20, 16
        r = y*rows
        row = np.floor(r)
        c = x*cols+.5*(row % 2)
        table = rng.standard_normal((rows, cols), dtype=np.float32)[row.astype("i") % rows, np.floor(c).astype("i") % cols]
        drop = r-row
        side = clip((.045-abs(c-np.rint(c)))*30)
        lip = clip((.09-drop)*14)
        value = table*8+clouds*4+fine*3-side*26-lip*24
        height = -side*.8-lip*.9+table*.2+fine*.1
        strength = .55
    elif kind == "lumps":
        near, second, shade = cells(26, .08)
        n2, s2, shade2 = cells(61, .05)
        facet = clip((second-near)*2.2)
        facet2 = clip((s2-n2)*2.6)
        value = shade*7+shade2*6+(facet-.5)*22+(facet2-.5)*13+fine*3+clip(shade2-1.2)*36
        height = facet*1.2+facet2*.5+fine*.05
        strength = .9
    else:
        rows, cols = 24, 18
        r = y*rows+.05*noise(60)
        row = np.floor(r)
        c = x*cols+.5*(row % 2)+.05*noise(70)
        table = rng.standard_normal((rows, cols), dtype=np.float32)[row.astype("i") % rows, np.floor(c).astype("i") % cols]
        gap = np.minimum(abs(c-np.rint(c)), abs(r-np.rint(r)))
        joint = clip((.13-gap)*9)
        frost = clip(joint*1.1+clouds*.3+noise(60)*.25-.32)
        value = table*9+fine*5+clouds*4
        tint += frost[..., None]*(np.array([212, 219, 226])-base)*.85
        height = -joint*.9+frost*.35+fine*.12
        strength = .6
    surfaces.write(folder/f"T_{name}.png", base+value[..., None]+tint)
    slopes = [strength*(np.roll(height, 1, k)-np.roll(height, -1, k)) for k in (1, 0)]
    vec = np.stack([*slopes, np.ones_like(height)], axis=-1)
    surfaces.write(folder/f"T_{name}_N.png", (vec/np.linalg.norm(vec, axis=-1, keepdims=True)+1)*127.5)
    return True
