"""Synthesize the tile set in Blender's Python. No photos, libraries or image inputs."""
import struct
import zlib

import numpy as np


def write(path, data):
    def chunk(tag, raw):
        return struct.pack(">I",len(raw))+tag+raw+struct.pack(">I", zlib.crc32(tag+raw))
    h, w, _ = data.shape
    rows = b"".join(b"\0"+row.tobytes() for row in data.clip(0,255).astype(np.uint8))
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+
                     chunk(b"IDAT",zlib.compress(rows,4))+chunk(b"IEND",b""))


def create(folder, name, spec):
    color, kind, scale = spec
    key = zlib.crc32(repr(spec).encode())
    rng = np.random.default_rng(key)
    suffix = "T_"+name
    path = folder / (suffix+".png")
    normal = folder / (suffix+"_N.png")
    bump = kind in ("ground","brick","wood","tarp","plaster","metal","paint")
    size = {"ground": 2048,"sky": 1024,"brick":1024,"plain":128,"glass":128,
            "cloth":256,"tarp":1024}.get(kind, 512)
    v = np.arange(size,dtype="f")/size
    x,y = v[None,:],v[:,None]
    def noise(cols, rows=None):
        rows = rows or cols
        sample = rng.standard_normal((rows,cols),dtype=np.float32)
        def weights(n):
            pos = v*n
            i = pos.astype(np.int32)
            t = pos-i.astype("f")
            return i,(i+1)%n,t*t*(3-2*t)
        i,j,t = weights(cols)
        p,q,u = weights(rows)
        strip = sample[:,i]*(1-t)+sample[:,j]*t
        return strip[p]*(1-u[:,None])+strip[q]*u[:,None]

    def clip(a):
        return np.clip(a,0,1)

    base = np.array(list(bytes.fromhex(color.lstrip("#"))),dtype="f")
    grain = rng.standard_normal((size,size),dtype=np.float32)
    clouds = sum(noise(2**i)*.79**(i-2) for i in range(2,9))
    grit = noise(size//4)*.65 + .74*grain
    if kind == "sky":
        light = clip((.8-y)*3)
        whorl = noise(10,27)*.35 + noise(20,54)*.17 + noise(52,135)*.066
        haze = clip((clouds*.32+whorl+.4)*light)
        zenith, horizon = np.array([139,162,183]), np.array([255,192,109])
        d = np.cos((x-.865)*6.283)*np.cos((y-.8)*1.963)*.978+np.sin((.8-y)*1.963)*.208
        sun = clip(d)**10
        a = (clip(light*.84+sun*.4)[:,:,None])
        rgb = zenith*(1-a)+horizon*a
        rgb += ((haze-.45)*32+sun*55)[:,:,None]
        write(path,rgb)
        return False

    tint = 0
    strength = .32
    if kind == "ground":
        # Broken, weathered hardpan. Two nearest jittered cell centres define fine fissures.
        dx = x*29+clouds*.046+grit*.022
        dy = y*29+noise(43)*.071+noise(264)*.022+grit*.012
        ia,ja = np.floor(dx).astype("i"),np.floor(dy).astype("i")
        seeds = rng.random((29,29,2),dtype=np.float32)*.86+.07
        near = np.full_like(dx,8)
        second = near.copy()
        for i in (-1,0,1):
            for j in (-1,0,1):
                off = seeds[(ia+i)%29,(ja+j)%29]
                d = (ia+i+off[:,:,0]-dx)**2 + (ja+j+off[:,:,1]-dy)**2
                second = np.minimum(second,np.maximum(near,d))
                near = np.minimum(near,d)
        cracks = clip(1-(second-near)*33)*clip(noise(24)*.64+.35)
        stains = clip((noise(7)+noise(16)*.6+noise(68)*.28+grit*.13-.53)*.92)
        flecks = clip((noise(438)+grain*.37-1.6)*2.3)
        rim = clip((np.maximum(abs(x-.5)*32-11.2,abs(y-.5)*32-12.5))*.86)
        value = -13+clouds*9.5+noise(114)*4.7+noise(585)*4+grit*6.2-stains*26-cracks*47-flecks*18-rim*24
        tint = stains[...,None]*np.array([2,4,10])
        height = grit*.16 + clouds*.4 + noise(360)*.23 - cracks*.77 - flecks*.2
        strength = .51
    elif kind == "brick":
        row = y*20 + .014*grit + .009*clouds
        col = x*10 + .5*(np.floor(row)%2) + .008*grit
        gap = np.minimum(np.abs(col-np.rint(col))*2, np.abs(row-np.rint(row)))
        mort = clip((.062-gap)*25)
        edge = clip((.12-gap)*16)
        stones = rng.standard_normal((20,10),dtype=np.float32)[np.floor(row).astype("i")%20,np.floor(col).astype("i")%10]
        value = clouds*7 + grit*7 + stones*8 - mort*26 - edge*10
        height = -.7*edge-.5*mort+grit*.17+stones*.16
        strength = .56
    elif kind == "plaster":
        chips = clip((clouds+grit*.41-1.92)*3)
        damp = clip(.8*noise(49,4)+.55*clouds-.61)
        value = clouds*6.8 + grit*7.7 - chips*19 - damp*17
        height = grit*.29 + clouds*.27 - chips*.54
        strength = .41
    elif kind == "wood":
        fibers = noise(128,8)*.65 + noise(270,11)*.4
        knots = np.sin((x*66+noise(9,4)*.37+noise(22,4)*.18)*6.283)
        value = fibers*18+knots*7+clouds*8+grain*5
        height = fibers*.34 + knots*.13 + grit*.12
    elif kind == "tarp":
        pleat = noise(6,72)*.51 + noise(18,166)*.28 + noise(20,34)*.28
        value = pleat*7 + clouds*6.5 + grit*3.2
        height = pleat*.62 + grain*.076
        strength = .62
    elif kind == "paint":
        # Sun-bleached enamel under dust. Fine hairlines break the sheen.
        dust = clip(clouds*.34+noise(31)*.22-.12)
        hair = clip((noise(9,410)*noise(23)-1.35)*1.3)
        chips = clip((noise(170)+grain*.2-2.35)*3)
        value = clouds*2.1 + grit*.9 + hair*9 - chips*34
        tint = dust[...,None]*np.array([19,15,8])
        height = grit*.018 - chips*.4
    elif kind == "metal":
        patina = clip((clouds+grain*.38-1.8)*1.8)
        value = grit*4.5 + clouds*4 + noise(82,6)*3.1 - patina*14
        tint = patina[...,None]*np.array([21,-1,-10])
        height = grit*.11 - patina*.42
    else:
        value = clouds*3 + grit*3.3
    write(path, base+value[:,:,None]+tint)
    if bump:
        # DirectX tangent-space convention. Blender flips green in its node graph.
        slopes = [strength*(np.roll(height,1,k)-np.roll(height,-1,k)) for k in (1,0)]
        vec = np.stack([*slopes, np.ones_like(height)],axis=-1)
        write(normal, (vec/np.linalg.norm(vec,axis=-1,keepdims=True)+1)*127.5)
    return bump
