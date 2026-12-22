"""Surface synthesis for the kinds Crash does not have. The others come from Crash's own generator."""
import zlib

import numpy as np

import surfaces

OWN = {"stone", "bark", "birch", "film", "turf", "soil", "straw", "pebble"}
ROUGH = {"glass": .28, "metal": .64, "tarp": .58, "paint": .5, "film": .55}
SIZES = {"turf": 2048, "soil": 1024, "stone": 1024, "pebble": 1024}


def clip(a):
    return np.clip(a, 0, 1)


def create(folder, key, spec):
    color, kind, scale = spec
    if kind not in OWN:
        return surfaces.create(folder, key, spec)
    size = SIZES.get(kind, 512)
    rng = np.random.default_rng(zlib.crc32(repr((key, spec)).encode()))
    v = np.arange(size, dtype="f")/size
    x, y = np.broadcast_to(v[None, :], (size, size)), np.broadcast_to(v[:, None], (size, size))

    def noise(cols, rows=None):
        rows = rows or cols
        sample = rng.standard_normal((rows, cols), dtype=np.float32)
        def weights(n):
            pos = v*n
            i = pos.astype(np.int32)
            t = pos-i.astype("f")
            return i, (i+1) % n, t*t*(3-2*t)
        i, j, t = weights(cols)
        p, q, u = weights(rows)
        strip = sample[:, i]*(1-t)+sample[:, j]*t
        return strip[p]*(1-u[:, None])+strip[q]*u[:, None]

    def cells(n, m, warp=.05, jitter=.7):
        """Distance to the nearest and second nearest seed, and the id of the nearest."""
        dx, dy = x*n+noise(17)*warp+noise(60)*warp*.4, y*m+noise(17)*warp+noise(60)*warp*.4
        ia, ja = np.floor(dx).astype(int), np.floor(dy).astype(int)
        seeds = rng.random((m, n, 2), dtype=np.float32)*jitter+(1-jitter)/2
        tone = rng.standard_normal((m, n), dtype=np.float32)
        near, second, ident = np.full_like(dx, 9), np.full_like(dx, 9), np.zeros_like(dx)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                a, b = (ja+j) % m, (ia+i) % n
                d = np.hypot(ia+i+seeds[a, b, 0]-dx, ja+j+seeds[a, b, 1]-dy)
                second = np.minimum(second, np.maximum(near, d))
                ident = np.where(d < near, tone[a, b], ident)
                near = np.minimum(near, d)
        return near, second, ident

    base = np.array(list(bytes.fromhex(color.lstrip("#"))), dtype="f")
    grain = rng.standard_normal((size, size), dtype=np.float32)
    clouds = sum(noise(2**i)*.79**(i-2) for i in range(2, 8))
    grit = noise(size//4)*.6+grain*.6
    tint = np.zeros((size, size, 3), dtype="f")
    strength = .5
    if kind == "stone":
        near, second, ident = cells(7, 11)
        gap = second-near
        joint = clip((.13-gap)*14)
        value = ident*13+clouds*6+grit*6-joint*20
        tint += (ident[..., None]*np.array([5, 1, -5]))
        tint += joint[..., None]*np.array([14, 9, 0])
        height = clip(gap*3.4)*3.2+grit*.2+noise(60)*.35
        strength = .75
    elif kind == "bark":
        ridge = np.abs(noise(26, 7)*.8+noise(52, 13)*.5)
        crack = clip(.42-ridge)*2.2
        value = 10-crack*42+clouds*6+grit*6
        tint += clip(noise(5)*.7-.2)[..., None]*np.array([-6, 6, -8])
        height = -crack*2.6+grit*.22+noise(110, 40)*.3
        strength = .8
    elif kind == "birch":
        dash = clip((noise(9, 90)*.9+noise(24, 160)*.4-1.0)*2.4)
        scar = clip((noise(5, 9)-1.25)*3)
        value = clouds*7+grit*4-dash*92-scar*110
        height = -dash*.7-scar*1.1+grit*.09
    elif kind == "film":
        # Whitewashed glass or old foil: runs of dirt from top to bottom.
        run = noise(60, 4)*.6+noise(140, 7)*.4
        algae = clip(noise(6, 5)*.5+run*.35-.25)
        value = run*8+clouds*7+grit*2.5
        tint -= algae[..., None]*np.array([44, 30, 46])
        height = run*.05+grit*.03
        strength = .2
    elif kind == "turf":
        clump = noise(40)*.5+noise(95)*.5+noise(230)*.45
        bare = clip(noise(9)*.75+noise(26)*.45+clump*.25-.95)
        blade = noise(700, 180)*.5+noise(180, 700)*.5+grain*.5
        value = clump*8+blade*9+clouds*6
        tint += bare[..., None]*np.array([26, 9, 10])
        tint += clip(noise(14)*.6)[..., None]*np.array([14, 6, -6])
        height = clump*.5+blade*.5
        strength = .55
    elif kind == "soil":
        near, second, ident = cells(34, 34, .2, .9)
        clod = clip(.55-near)*clip(ident)*1.4
        damp = clip(noise(6)*.7+noise(15)*.4-.35)
        value = clouds*8+grit*8+clod*16-damp*20
        height = clod*1.6+grit*.4+noise(120)*.5
        strength = .7
    elif kind == "pebble":
        near, second, ident = cells(26, 26, .1, .85)
        dome = clip(1-near*1.7)
        value = ident*15+dome*24-22+grit*4+clouds*4
        tint += ident[..., None]*np.array([4, 0, -5])
        height = dome*3+grit*.1
        strength = .7
    else:  # straw, grain along V
        stalk = noise(210, 9)*.6+noise(256, 23)*.5+noise(90, 5)*.35
        dark = clip(-noise(128, 14)-.6)
        value = stalk*17+clouds*5+grain*5-dark*34
        height = stalk*.8-dark*1.1
        strength = .7
    surfaces.write(folder/f"T_{key}.png", base+value[:, :, None]+tint)
    slopes = [strength*(np.roll(height, 1, k)-np.roll(height, -1, k)) for k in (1, 0)]
    vec = np.stack([*slopes, np.ones_like(height)], axis=-1)
    surfaces.write(folder/f"T_{key}_N.png", (vec/np.linalg.norm(vec, axis=-1, keepdims=True)+1)*127.5)
    return True
