"""Village tile set: brick bonds, roof tiles, slate, setts, turf, straw and water. No image inputs."""
import zlib

import numpy as np

import surfaces

KINDS = {"bond", "limewash", "pantile", "slate", "setts", "turf", "straw", "water", "rubblestone"}
STRENGTH = {"bond": 1.1, "limewash": .9, "pantile": 2.6, "slate": 1.5, "setts": 2.2, "turf": 1.0,
            "straw": 1.0, "water": .8, "rubblestone": 1.9}


def clip(a):
    return np.clip(a, 0, 1)


def create(folder, name, spec):
    color, kind, _ = spec
    if kind not in KINDS:
        return surfaces.create(folder, name, spec)
    rng = np.random.default_rng(zlib.crc32(repr(spec).encode()))
    size = 1024
    v = (np.arange(size, dtype="f")+.5)/size
    x, y = v[None, :], 1-v[:, None]

    def noise(cols, rows=None):
        rows = rows or cols
        sample = rng.standard_normal((rows, cols), dtype=np.float32)

        def weights(n, pos):
            i = np.floor(pos*n).astype(np.int32)
            t = pos*n-i
            return i % n, (i+1) % n, t*t*(3-2*t)
        i, j, t = weights(cols, v)
        p, q, u = weights(rows, v)
        strip = sample[:, i]*(1-t)+sample[:, j]*t
        return strip[p]*(1-u[:, None])+strip[q]*u[:, None]

    def cells(col, row, cols, rows):
        table = rng.standard_normal((rows, cols), dtype=np.float32)
        return table[np.floor(row).astype("i") % rows, np.floor(col).astype("i") % cols]

    base = np.array(list(bytes.fromhex(color.lstrip("#"))), dtype="f")
    grain = rng.standard_normal((size, size), dtype=np.float32)
    clouds = sum(noise(2**i)*.75**(i-2) for i in range(2, 9))*.6
    grit = noise(size//4)*.6+grain*.5
    tint = np.zeros((size, size, 3), dtype="f")

    if kind in ("bond", "limewash"):
        rows, cols = 32, 11
        row = y*rows+.05*noise(60)+.03*grit
        col = x*cols+.5*(np.floor(row) % 2)+.03*noise(70)
        side = np.minimum(np.abs(col-np.rint(col))*2.8, np.abs(row-np.rint(row)))
        mortar = clip((.115-side)*16)
        tone = cells(col, row, cols, rows)
        burnt = clip(cells(col, row, cols, rows)-1.25)
        value = tone*10+clouds*7+grit*5-burnt*34
        tint += (tone*4)[..., None]*np.array([1.4, .3, -.4])
        lime = np.array([158, 150, 134], dtype="f")
        soot = clip(noise(5, 3)*.5+clouds*.5-.25)
        rgb = (base+value[..., None]+tint)*(1-mortar[..., None])+(lime+(clouds*8+grit*6)[..., None])*mortar[..., None]
        rgb -= (soot*18)[..., None]
        height = tone*.12+grit*.12-mortar*1.05
        if kind == "limewash":
            # Paint has worn off in patches and first from the brick arrises.
            worn = clip((clouds*.9+noise(22)*.5+tone*.25+grit*.12-1.02)*2.6)[..., None]
            brick = np.array([134, 84, 66], dtype="f")+value[..., None]
            damp = clip(noise(30, 4)*.45+clouds*.5-.35)
            white = base+(clouds*5+grit*3-mortar*13-damp*20)[..., None]
            rgb = white*(1-worn)+(brick*(1-mortar[..., None])+lime*mortar[..., None])*worn
            height = height*.62-worn[..., 0]*.12
    elif kind == "pantile":
        rows, cols = 6, 9
        row = y*rows+.018*noise(18)
        col = x*cols+.02*noise(12)
        f, w = col-np.floor(col), row-np.floor(row)
        roll = np.where(f < .62, -.42*np.sin(f/.62*np.pi), .95*np.sin((f-.62)/.38*np.pi))
        lap = clip(1-w*22)
        tone = cells(col, row, cols, rows)
        moss = clip(noise(14)*.4+clouds*.7+noise(90)*.25-.45)
        rgb = base+(tone*5.5+clouds*10+grit*5+roll*22-lap*52-12*(1-w))[..., None]
        rgb += tone[..., None]*np.array([4, 0, -2])
        rgb = rgb*(1-.62*moss[..., None])+np.array([86, 84, 58])*.62*moss[..., None]
        height = roll*11+(1-w)*2.2+grit*.08+moss*.15
    elif kind == "slate":
        rows, cols = 12, 9
        row = y*rows+.03*noise(80)
        col = x*cols+.5*(np.floor(row) % 2)+.02*noise(80)
        f, w = np.abs(col-np.rint(col)), row-np.floor(row)
        gap = clip(1-f*42)
        lap = clip(1-w*18)
        tone = cells(col, row, cols, rows)
        lichen = clip((noise(210)+noise(18)*.6-1.55)*2)
        rgb = base+(tone*7+clouds*8+grit*4-gap*34-lap*40)[..., None]+lichen[..., None]*np.array([28, 26, 8])
        height = (1-w)*1.5+tone*.4-gap*.9+grit*.16
    elif kind == "setts":
        rows, cols = 26, 17
        row = y*rows+.10*noise(20)+.05*noise(80)
        shift = rng.random(rows).astype("f")[np.floor(row).astype("i") % rows]
        col = x*cols+shift+.06*noise(60)
        f, w = np.abs(col-np.rint(col)), np.abs(row-np.rint(row))
        edge = np.minimum(f*1.5, w)
        dome = clip(edge*4.4)**.55
        joint = clip((.105-edge)*18)
        tone = cells(col, row, cols, rows)
        earth = clip(clouds*.7+noise(9)*.35-.35)
        rgb = base+(tone*11+clouds*6+grit*6+(dome-.8)*26)[..., None]+tone[..., None]*np.array([-1, 0, 3])
        fill = np.array([82, 74, 58], dtype="f")+(grit*9+clouds*8)[..., None]
        k = clip(joint+earth*.5)[..., None]
        rgb = rgb*(1-k)+fill*k
        height = dome*3.0*(1-.5*earth)+tone*.3+grit*.16
    elif kind == "rubblestone":
        px, py = x*9+.10*noise(30), y*13+.10*noise(34)
        ia, ja = np.floor(px).astype("i"), np.floor(py).astype("i")
        seeds = rng.random((13, 9, 2), dtype=np.float32)*.7+.15
        near = np.full_like(px, 9)
        second, pick = near.copy(), np.zeros_like(ia)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                q = seeds[(ja+j) % 13, (ia+i) % 9]
                dist = np.hypot(ia+i+q[..., 0]-px, ja+j+q[..., 1]-py)
                second = np.minimum(second, np.maximum(near, dist))
                pick = np.where(dist < near, ((ja+j) % 13)*9+(ia+i) % 9, pick)
                near = np.minimum(near, dist)
        dome = clip((second-near)*3.4)
        tone = rng.standard_normal(117).astype("f")[pick]
        joint = clip(1-dome*3.2)
        rgb = base+(tone*13+clouds*8+grit*7+(dome-.7)*14)[..., None]
        rgb = rgb*(1-joint[..., None])+np.array([128, 121, 104])*joint[..., None]
        height = dome**.6*2.4+tone*.3+grit*.22
    elif kind == "turf":
        blades = noise(420, 90)*.6+noise(700, 160)*.5+noise(300, 300)*.35
        bare = clip(clouds*.9+noise(20)*.3-.75)
        rgb = base+(blades*13+clouds*9+grit*4)[..., None]+(noise(11)*5)[..., None]*np.array([1.4, .7, -.4])
        soil = np.array([96, 82, 60], dtype="f")+(grit*10+clouds*8)[..., None]
        rgb = rgb*(1-bare[..., None])+soil*bare[..., None]
        height = blades*.8*(1-bare)+grit*.2
    elif kind == "straw":
        stalks = noise(24, 300)*.6+noise(40, 480)*.6+noise(300, 60)*.25
        rgb = base+(stalks*20+clouds*9+grain*5)[..., None]
        height = stalks*.9
    else:
        ripple = noise(18, 42)*.6+noise(40, 95)*.35+noise(9, 16)*.6
        rgb = base+(ripple*3+clouds*4)[..., None]
        height = ripple*1.3
    surfaces.write(folder/f"T_{name}.png", rgb)
    slopes = [STRENGTH[kind]*.27*s*(np.roll(height, 1, k)-np.roll(height, -1, k)) for k, s in ((1, 1), (0, 1))]
    vec = np.stack([*slopes, np.ones_like(height)], axis=-1)
    surfaces.write(folder/f"T_{name}_N.png", (vec/np.linalg.norm(vec, axis=-1, keepdims=True)+1)*127.5)
    return True
