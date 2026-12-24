"""Surfaces only this set has. Snow, small brick and setts come from frost.py."""
import zlib

import numpy as np

import frost
import surfaces

SIZE = {"gravel": 2048, "paper": 1024, "planks": 1024, "ashlar": 1024, "enamel": 1024}


def create(folder, name, spec):
    color, kind, scale = spec
    if kind not in SIZE:
        return frost.create(folder, name, spec)
    n = SIZE[kind]
    rng = np.random.default_rng(zlib.crc32(repr(spec).encode()))
    v = np.arange(n, dtype="f")/n
    x, y = v[None, :], v[:, None]

    def noise(cols, rows=None):
        rows = rows or cols
        table = rng.standard_normal((rows, cols), dtype=np.float32)
        def weights(k):
            i = (v*k).astype(np.int32)
            t = v*k-i
            return i, (i+1) % k, t*t*(3-2*t)
        i, j, t = weights(cols)
        p, q, u = weights(rows)
        strip = table[:, i]*(1-t)+table[:, j]*t
        return strip[p]*(1-u[:, None])+strip[q]*u[:, None]

    def clip(a):
        return np.clip(a, 0, 1)

    base = np.array(list(bytes.fromhex(color.lstrip("#"))), dtype="f")
    grain = rng.standard_normal((n, n), dtype=np.float32)
    clouds = sum(noise(2**i)*.72**(i-2) for i in range(2, 9))
    fine = noise(n//4)*.6+.5*grain
    tint = np.zeros((n, n, 3), "f")
    strength = .5
    if kind == "gravel":
        # Broken brick and mortar in three sizes, under dust.
        height = np.zeros((n, n), "f")
        value = clouds*4+fine*6
        palette = np.array([[104, 62, 48], [122, 78, 60], [142, 134, 122], [96, 90, 84], [160, 152, 138]], "f")
        for count, cover, lift in ((90, .55, .5), (44, .42, .9), (19, .3, 1.4)):
            a, b = x*count+.12*noise(count*3), y*count+.12*noise(count*3)
            ia, ib = np.floor(a).astype("i"), np.floor(b).astype("i")
            seat = rng.random((count, count, 5), dtype=np.float32)
            cell = seat[ib % count, ia % count]
            turn = cell[..., 2]*3.14
            u, w = a-ia-.5-(cell[..., 0]-.5)*.2, b-ib-.5-(cell[..., 1]-.5)*.2
            p, q = u*np.cos(turn)+w*np.sin(turn), -u*np.sin(turn)+w*np.cos(turn)
            edge = np.maximum(abs(p)/.36, abs(q)/(.18+.14*cell[..., 3]))
            stone = clip((1-edge)*9)*(cell[..., 4] < cover)
            shade = clip((1.22-edge)*4)*(cell[..., 4] < cover)
            pick = palette[(cell[..., 3]*4.99).astype("i")]
            value -= (shade-stone)*24
            tint = tint*(1-stone[..., None])+(pick-base)*stone[..., None]
            height = np.maximum(height, stone*lift)
        dust = clip(clouds*.3+noise(24)*.3+.25)[..., None]*.55
        tint = tint*(1-dust)
        height += fine*.1
        strength = 1.1
    elif kind == "paper":
        # Faded wall paper: a stripe and a small sprig, with damp and torn bits.
        stripe = clip(np.cos(x*6.283*12)*6)
        a, b = x*12, y*16+.5*(np.floor(x*12) % 2)
        d = np.hypot((a-np.floor(a)-.5)*1.1, b-np.floor(b)-.5)
        petal = np.arctan2(b-np.floor(b)-.5, a-np.floor(a)-.5)
        sprig = clip((.2+.06*np.cos(petal*5)-d)*14)
        damp = clip(noise(5, 3)*.6+clouds*.4-.1)
        torn = clip((clouds+noise(40)*.5-1.7)*8)
        value = clouds*4+fine*2-stripe*9-damp*30
        tint = sprig[..., None]*np.array([34, 12, 2])+damp[..., None]*np.array([6, 0, -10])
        tint += torn[..., None]*(np.array([178, 168, 148])-base)
        height = fine*.1-torn*.6
        strength = .35
    elif kind == "planks":
        rows = 10
        r = y*rows
        row = np.floor(r)
        shift = rng.random(rows)[row.astype("i") % rows]
        shade = rng.standard_normal((rows, 3))[row.astype("i") % rows, np.floor(x*3+shift*0).astype("i") % 3]
        gap = clip((.045-abs(r-np.rint(r)))*34)
        fibre = noise(12, 300)*.6+noise(26, 420)*.4
        wear = clip(clouds*.35+noise(14)*.2)
        value = shade*8+fibre*9+fine*2-gap*46+wear*12
        height = fibre*.3-gap+shade*.08
    elif kind == "ashlar":
        rows, cols = 5, 3
        r = y*rows
        row = np.floor(r)
        c = x*cols+.5*(row % 2)
        gap = np.minimum(abs(c-np.rint(c))*1.7, abs(r-np.rint(r)))
        joint = clip((.035-gap)*60)
        table = rng.standard_normal((rows, cols))[row.astype("i") % rows, np.floor(c).astype("i") % cols]
        pits = clip((noise(210)+grain*.3-1.5)*2)
        streak = clip(noise(60, 3)*.5+clouds*.3-.2)
        value = table*6+clouds*6+fine*5-joint*40-pits*22-streak*22
        height = -joint-pits*.6+fine*.2+clouds*.2
    else:
        # Tram enamel: paint that has blistered off to rust.
        rust = clip((clouds*.8+noise(90)*.5+noise(260)*.3-1.45)*5)
        rim = clip((clouds*.8+noise(90)*.5+noise(260)*.3-1.2)*5)-rust
        run = clip(noise(150, 5)*.5+clouds*.3-.5)
        value = clouds*3+fine*1.8-run*14
        tint = rust[..., None]*(np.array([88, 56, 40])-base)+rim[..., None]*12+run[..., None]*np.array([8, -4, -10])
        height = -rust*.6+fine*.05
        strength = .4
    surfaces.write(folder/f"T_{name}.png", base+value[..., None]+tint)
    slopes = [strength*(np.roll(height, 1, k)-np.roll(height, -1, k)) for k in (1, 0)]
    vec = np.stack([*slopes, np.ones_like(height)], axis=-1)
    surfaces.write(folder/f"T_{name}_N.png", (vec/np.linalg.norm(vec, axis=-1, keepdims=True)+1)*127.5)
    return True
