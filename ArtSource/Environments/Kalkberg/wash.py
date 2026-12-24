"""Seeded limewash for eight metres of wall: rain marks, flaked coats and hairline cracks."""
import zlib

import numpy as np

import surfaces


def create(folder, name, spec):
    color, _, _ = spec
    rng = np.random.default_rng(zlib.crc32(repr(spec).encode()))
    size = 2048
    v = np.arange(size, dtype="f")/size

    def noise(cols, rows=None):
        rows = rows or cols
        a = rng.standard_normal((rows, cols), dtype=np.float32)
        def axis(n):
            p = v*n; i = p.astype(int); t = p-i
            return i, (i+1) % n, t*t*(3-2*t)
        i, j, t = axis(cols); p, q, u = axis(rows)
        s = a[:, i]*(1-t)+a[:, j]*t
        return s[p]*(1-u[:, None])+s[q]*u[:, None]

    clip = lambda a: np.clip(a, 0, 1)
    broad = noise(5)+.6*noise(11)+.35*noise(27)
    fine = noise(90)*.6+noise(240)*.5+rng.standard_normal((size, size), dtype=np.float32)*.35
    rain = clip((noise(150, 7)*.7+noise(60, 5)*.6+noise(330, 16)*.35+broad*.3-.75)*.85)
    old = clip((noise(9)+noise(23)*.7+noise(70)*.45+noise(190)*.25-1.35)*9)
    rim = clip((noise(9)*0+old)*(1-old)*4)
    line = lambda n, w: clip(1-abs(noise(n)+.35*noise(n*4)+.12*noise(n*16))*w)
    crack = line(7, 95)*clip(noise(6)*1.6-.2)
    dust = clip(broad*.45-.1)
    rgb = np.array(list(bytes.fromhex(color.lstrip("#"))), dtype="f")+(broad*4+fine*5.5-crack*52-rim*13)[..., None]
    rgb -= rain[..., None]*np.array([31, 36, 44]); rgb -= old[..., None]*np.array([22, 30, 42]); rgb -= dust[..., None]*np.array([5, 11, 21])
    surfaces.write(folder/f"T_{name}.png", rgb)
    high = fine*.16+broad*.2-old*.75-crack*.8
    slope = [.6*(np.roll(high, 1, k)-np.roll(high, -1, k)) for k in (1, 0)]
    n = np.stack([*slope, np.ones_like(high)], -1)
    surfaces.write(folder/f"T_{name}_N.png", (n/np.linalg.norm(n, axis=-1, keepdims=True)+1)*127.5)
    return True
