"""Extra tile textures for weathered concrete housing. Synthesised, no image inputs.

The 'cast' and 'pebble' kinds line up with a 3 metre panel: with a scale of 3 the
joints, the damp at the foot and the run-off from the top land on the panel edges.
"""
import zlib

import numpy as np

import surfaces

OWN = {"cast", "pebble", "ceramic", "peel", "paper", "lino", "parquet", "earth", "corroded", "stained", "break"}
UNDER = {"flats_mint": "a9a794", "flats_blue": "a9a794", "flats_roomwhite": "a08f78", "flats_hall": "a39d8c",
         "flats_doorred": "86705a", "flats_doorblue": "86705a",
         "flats_paper_a": "a79c86", "flats_paper_b": "a79c86"}


def rgb(text):
    return np.array(list(bytes.fromhex(text.lstrip("#"))), dtype="f")


def create(folder, name, spec):
    color, kind, scale = spec
    if kind not in OWN:
        return surfaces.create(folder, name, spec)
    rng = np.random.default_rng(zlib.crc32((name+repr(spec)).encode()))
    size = 1024
    v = np.arange(size, dtype="f")/size
    x, y = v[None, :], v[:, None]

    def noise(cols, rows=None):
        rows = rows or cols
        grid = rng.standard_normal((rows, cols), dtype=np.float32)

        def axis(n):
            p = v*n
            i = p.astype(np.int32)
            t = p-i
            return i, (i+1) % n, t*t*(3-2*t)
        i, j, t = axis(cols)
        p, q, u = axis(rows)
        s = grid[:, i]*(1-t)+grid[:, j]*t
        return s[p]*(1-u[:, None])+s[q]*u[:, None]

    def clip(a):
        return np.clip(a, 0, 1)

    grain = rng.standard_normal((size, size), dtype=np.float32)
    clouds = sum(noise(2**i)*.74**(i-2) for i in range(2, 9))*.5
    fine = noise(256)*.6+noise(400)*.5
    grit = fine+.45*grain
    base = rgb(color)[None, None, :]
    strength = .45
    # Height above the panel foot, 0..1, and distance to the side joints.
    up = (.5-y) % 1.0
    side = np.minimum(x % 1, 1-x % 1)
    side = np.abs(((x+.5) % 1)-.5)
    if kind in ("cast", "pebble"):
        runs = clip(noise(90, 3)*.7+noise(210, 4)*.45-.35)*clip(up*1.7-.25)
        foot = clip(.16-up+.05*noise(24, 6))*3.4
        joint = clip(.022-side+.004*noise(8, 60))*26+clip(up-.978+.004*noise(60, 8))*22
        rust = clip(noise(40, 2)*.8+noise(140, 3)*.4-1.15)*clip(up*1.4)*clip(noise(5)+.6)
        soil = clip(noise(7, 5)*.55+noise(22, 9)*.4-.25)
        damp = runs*46+foot*32+clip(joint)*34+soil*20
        if kind == "cast":
            pores = clip((noise(330)+.5*grain-2.05)*2.6)
            lift = np.abs(np.sin(up*np.pi*5))<.03
            value = clouds*11+grit*4.6-damp-pores*30-lift*6
            chips = clip((clouds+.25*fine-1.75)*3)
            value += chips*16
            height = grit*.13+clouds*.25-pores*.6-chips*.5
        else:
            n = 150
            i, j = np.floor(x*n).astype(int), np.floor(y*n).astype(int)
            seed = rng.random((n, n, 3), dtype=np.float32)
            near, shade = np.full((size, size), 9, dtype="f"), np.zeros((size, size), dtype="f")
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    s = seed[(j+b) % n, (i+a) % n]
                    d = (i+a+s[..., 0]-x*n)**2+(j+b+s[..., 1]-y*n)**2
                    shade = np.where(d < near, s[..., 2], shade)
                    near = np.minimum(near, d)
            stone = clip(1-near*1.5)
            value = (shade-.5)*44*clip(stone*3)+stone*12-14+clouds*7-damp*.9
            height = stone*1.1+.08*grit
            strength = .8
        pix = base+value[..., None]+(rust*58)[..., None]*np.array([.45, -.35, -.9])
        pix = pix-(foot*7)[..., None]*np.array([.6, -.1, .6])
    elif kind == "break":
        n = 46
        i, j = np.floor(x*n).astype(int), np.floor(y*n).astype(int)
        seed = rng.random((n, n, 4), dtype=np.float32)
        near, shade, big = np.full((size, size), 9, "f"), np.zeros((size, size), "f"), np.zeros((size, size), "f")
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                s = seed[(j+b) % n, (i+a) % n]
                d = np.sqrt((i+a+s[..., 0]-x*n)**2+(j+b+s[..., 1]-y*n)**2)-s[..., 3]*.35
                shade = np.where(d < near, s[..., 2], shade)
                near = np.minimum(near, d)
        stone = clip(1-near*2.2)
        solid = clip(stone*4)
        value = clouds*12+grit*9*(1-solid*.6)+(shade-.45)*40*solid
        height = stone*.9+grit*.35+clouds*.4
        strength = .9
        pix = base+value[..., None]
    elif kind == "ceramic":
        # Tiles of 15 cm. Lost pieces show the mortar bed.
        n = max(1, round(scale/.15))
        px, py = x*n, y*n
        i, j = np.floor(px).astype(int), np.floor(py).astype(int)
        gap = np.minimum(np.minimum(px-i, 1-px+i), np.minimum(py-j, 1-py+j))
        shade = rng.standard_normal((n, n), dtype=np.float32)
        grout = clip((.045-gap)*50)
        lost = (rng.random((n, n)) < .035)[j, i]
        dirt = clip(clouds*.5+noise(20)*.4)
        value = shade[j, i]*4.5+clouds*3+grit*1.5-dirt*20
        pix = base+value[..., None]
        bed = rgb("8d8779")+(grit*8+clouds*5)[..., None]
        k = np.maximum(grout*.8, lost)[..., None]
        pix = pix*(1-k)+bed*k-(dirt*6)[..., None]*np.array([0, .3, 1])
        height = -.9*grout-1.4*lost+.02*grit+.05*shade[j, i]
        strength = .7
    elif kind in ("peel", "paper"):
        under = rgb(UNDER.get(name, "a59f8e"))
        flake = clouds+.34*noise(48)+.16*noise(150)+.05*grain
        if kind == "paper":
            flake = noise(5, 3)*.8+noise(14, 5)*.5+noise(60, 24)*.18+.03*grain-.2
        k = clip((flake-.98)*14)
        rim = clip((flake-.86)*9)*(1-k)
        value = clouds*4+grit*1.7+rim*13
        pix = base+value[..., None]
        if kind == "paper":
            a = np.abs(((x*10) % 1)-.5)
            motif = (np.abs(np.sin(x*np.pi*20)*np.sin(y*np.pi*20)) > .82)*1.
            pix = pix+(motif*-15+(a > .46)*-12)[..., None]*np.array([.7, 1, 1.1])
        bed = under+(clouds*9+grit*6)[..., None]
        pix = pix*(1-k[..., None])+bed*k[..., None]
        damp = clip(noise(30, 4)*.5+noise(6)*.55-.5)
        pix = pix-(damp*32)[..., None]*np.array([.7, .8, 1.15])
        height = -k*.8+rim*.5+grit*.06
    elif kind == "lino":
        n = 8
        i, j = np.floor(x*n).astype(int), np.floor(y*n).astype(int)
        odd = (i+j) % 2
        gap = np.minimum(np.minimum(x*n-i, 1-x*n+i), np.minimum(y*n-j, 1-y*n+j))
        dirt = clip(clouds*.55+noise(24)*.35+.15)
        value = -odd*20+clouds*5+grit*2-clip((.02-gap)*60)*26-dirt*24
        pix = base+value[..., None]+(dirt*9)[..., None]*np.array([1, .3, -.8])
        height = -clip((.02-gap)*60)*.6+grit*.05
    elif kind == "parquet":
        rows = 14
        r = np.floor(y*rows).astype(int)
        shift = rng.random(rows)[r]
        c = np.floor((x+shift)*2.0).astype(int) % 2
        shade = rng.standard_normal((rows, 2), dtype=np.float32)[r, c]
        gap = np.minimum(y*rows-r, 1-y*rows+r)
        end = np.abs(((x+shift)*2.0) % 1-.5) > .492
        line = clip((.05-gap)*30)+end
        fibre = noise(12, 420)*.6+noise(30, 260)*.4
        dirt = clip(clouds*.6+noise(20)*.3)
        value = shade*9+fibre*9-line*34-dirt*24
        pix = base+value[..., None]+(dirt*6)[..., None]*np.array([0, .3, .8])
        height = -line*.8+fibre*.12
    elif kind == "earth":
        n = 60
        i, j = np.floor(x*n).astype(int), np.floor(y*n).astype(int)
        seed = rng.random((n, n, 4), dtype=np.float32)
        near, shade = np.full((size, size), 9, "f"), np.zeros((size, size), "f")
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                s = seed[(j+b) % n, (i+a) % n]
                d = np.sqrt((i+a+s[..., 0]-x*n)**2+(j+b+s[..., 1]-y*n)**2)+s[..., 3]*.9
                shade = np.where(d < near, s[..., 2], shade)
                near = np.minimum(near, d)
        stone = clip((.6-near)*3)
        wet = clip(clouds*.7+noise(9)*.4)
        value = clouds*12+grit*8-wet*18+stone*(shade-.2)*46
        pix = base+value[..., None]
        height = stone*.8+clouds*.5+grit*.3
        strength = .8
    elif kind == "stained":  # glazed ceramic with lime, dirt and hairline cracks
        dirt = clip(clouds*.5+noise(26, 6)*.4-.1)
        crack = clip(1-np.abs(noise(9)+.35*noise(40)+.1*noise(160))*46)*clip(noise(5)*.9)
        value = clouds*2+grit-dirt*30-crack*60
        pix = base+value[..., None]+(dirt*13)[..., None]*np.array([1, .2, -1.2])
        height = -crack*.4+grit*.02
    else:  # corroded: enamel eaten away by rust
        flake = clouds+.4*noise(40)+.2*noise(180)+.07*grain
        k = clip((flake-.62)*5)
        runs = clip(noise(120, 5)*.8-.4)
        value = clouds*3+grit*2
        pix = base+value[..., None]
        bed = rgb("5a3f31")+(noise(300)*9+grit*9+clouds*9)[..., None]*np.array([1, .75, .55])
        k = np.maximum(k, runs*.35)[..., None]
        pix = pix*(1-k)+bed*k
        height = -k[..., 0]*.4+grit*.12*k[..., 0]
    surfaces.write(folder/f"T_{name}.png", pix)
    dx, dy = (strength*2.2*(np.roll(height, 1, k)-np.roll(height, -1, k)) for k in (1, 0))
    vec = np.stack([dx, dy, np.ones_like(height)], axis=-1)
    surfaces.write(folder/f"T_{name}_N.png", (vec/np.linalg.norm(vec, axis=-1, keepdims=True)+1)*127.5)
    return True
