"""Generate original, periodic surface details using Blender's bundled Python and NumPy."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"Wawa")]
import district
import surfaces

OUT = HERE.parents[2]/"CallOfProMod/Saved/TexturePass"
# Tile width in metres, resolution, independent random seed.
TILES = {"ground": (2.0,1024,3257), "brick": (1.0,512,7148),
         "plaster": (.90,512,4801), "wood": (.74,512,8236)}


def synthesize(kind):
    metres,size,seed = TILES[kind]
    rng = np.random.default_rng(seed)
    coord = np.arange(size,dtype="f")/size

    def axis(p,n):
        i = np.floor(p*n).astype("i")
        t = p*n-i.astype("f")
        return i%n,(i+1)%n,t*t*(3-2*t)

    def noise(cols,rows=None,warp=0):
        # Periodic interpolation with optional sideways drift for the grain.
        rows = rows or cols
        grid = rng.standard_normal((rows,cols),dtype="f")
        i,j,t = axis(coord+warp,cols)
        p,q,u = axis(coord[:,None],rows)
        a = grid[p,i]*(1-t)+grid[p,j]*t
        b = grid[q,i]*(1-t)+grid[q,j]*t
        return a*(1-u)+b*u

    def sat(x):
        return np.clip(x,0,1)

    grit = rng.standard_normal((size,size),dtype="f")
    dust = noise(size//13)*.67 + noise(size//29)*.32
    fine = noise(size//3)*.74 + grit*.52
    # Relief in millimetres. Keep all large colour features in the existing maps.
    if kind == "ground":
        # Angular aggregate of different sizes, worn faces and porous binder.
        fragments = noise(132)*.72 + noise(292)*.55 + fine*.27
        exposed = sat((fragments+.14)*2) * sat(1.05+dust*.45)
        chips = sat((noise(74)+fine*.26-1.42)*2.8)
        pits = sat((-fragments-.99)*2.24)
        tone = .073*dust+.105*fine+.092*grit+.18*exposed+.29*chips-.27*pits
        height = .29*fine+.23*grit+.67*exposed+.71*chips-.88*pits
        finish = .97-.12*exposed-.16*chips+.03*dust
    elif kind == "brick":
        crystal = sat((noise(93)+fine*.35-1.06)*2)
        pits = sat((-fine-.35*dust-.97)*2.4)
        tone = .063*dust+.087*fine+.098*crystal-.24*pits
        height = .27*fine+.21*dust+.25*crystal-.76*pits
        finish = .96-.075*crystal+.022*dust
    elif kind == "plaster":
        # Pores are more visible beneath a thin trowelled finish.
        skim = sat(noise(16,54)*.35+.4)
        pits = sat((fine+.17*grit-1.31)*2.5) * (1-.75*skim)
        tone = .062*dust+.069*fine+.064*skim-.31*pits
        height = .19*fine+.18*dust+.26*skim-.75*pits
        finish = .99-.066*skim+.019*dust
    else:
        bend = .003*noise(9,4)+.0008*noise(21,8)
        fibres = noise(177,8,bend)*.71 + noise(250,28,bend)*.47
        splits = sat((-fibres-1.22)*3.1)
        tone = .032*fine+.043*dust+.14*fibres-.22*splits
        height = .089*fine+.24*fibres-.43*splits
        finish = .85+.042*fibres+.05*dust

    # Linear packed mask. Green has an extra bit in BC1. Double it in the
    # material for a neutral multiplier as mipmaps average out distant detail.
    tint = np.clip(tone-tone.mean(),-.66,.71)
    mask = np.stack([sat(finish),.5*(1+tint-tint.mean()),1-.21*sat(-height-.2)],axis=-1)
    # UE tangent-space convention. Wrap both axes for seamless central differences.
    slopes = [(np.roll(height,1,k)-np.roll(height,-1,k))*size/(2000*metres) for k in (1,0)]
    normal = np.stack([*slopes,np.ones_like(height)],axis=-1)
    normal /= np.linalg.norm(normal,axis=-1,keepdims=True)
    return mask,normal


def create():
    OUT.mkdir(exist_ok=True,parents=True)
    kit = district.build()
    used = sorted({slot for part in kit.parts.values() for slot in part["slots"]})
    plan = {}
    for kind,(metres,size,_) in TILES.items():
        # UV0 is metre-calibrated, including the 160 m road sheet.
        factors = {key:kit.materials[key][2]/metres for key in used if kit.materials[key][1]==kind}
        mask,normal = synthesize(kind)
        assert abs(mask[:,:,1].mean()-.5)<.0001 and .025<mask[:,:,1].std()<.15
        assert np.allclose(np.linalg.norm(normal,axis=-1),1,atol=.00001)
        assert normal[:,:,2].min()>.45
        # A periodic noise field should vary about as much across either
        # wrap boundary as between adjacent texels inside the tile.
        for field in (mask[:,:,1],normal[:,:,:2]):
            for axis in (0,1):
                row = np.moveaxis(field,axis,0)
                seam = np.mean((row[0]-row[-1])**2)
                interior = np.mean(np.diff(row,axis=0)**2)
                assert .6 < np.sqrt(seam/interior) < 1.65,(kind,axis)
        images = {}
        for suffix,pixels in (("M",mask),("N",.5+.5*normal)):
            path = OUT/f"T_Detail_{kind}_{suffix}.png"
            surfaces.write(path,np.rint(pixels*255))
            images[suffix] = hashlib.sha256(path.read_bytes()).hexdigest()
        plan[kind] = dict(materials=factors,hashes=images)
        print(f"{kind}: {len(factors)} materials, {size}px, {metres*1000/size:.2f} mm/texel, "
              f"contrast {2*mask[:,:,1].std():.3f}, mean normal z {normal[:,:,2].mean():.3f}")
    (OUT/"detail.json").write_text(json.dumps(plan,indent=2,sort_keys=True)+"\n",encoding="utf-8")


if __name__=="__main__":
    create()
