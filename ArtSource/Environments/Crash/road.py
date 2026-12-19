"""District-wide procedural pavement. Pixel row zero is the north (+Y) edge."""
import numpy as np

import surfaces


SIZE = 4096
STRIP = 128


def clip(a):
    return np.clip(a, 0, 1)


def weights(uv, n):
    p = uv*n
    i = p.astype(np.int32)
    t = p-i.astype(np.float32)
    return i, t*t*(3-2*t)


def noise(grid, u, v):
    n = len(grid)-1
    i,t = weights(u, n)
    j,s = weights(v, n)
    a = grid[j,i]*(1-t)+grid[j,i+1]*t
    b = grid[j+1,i]*(1-t)+grid[j+1,i+1]*t
    return a*(1-s)+b*s


def fractures(x, y, seeds):
    """Proximity to the boundary between the two closest pieces of pavement."""
    i = np.floor(x).astype(np.int32)
    j = np.floor(y).astype(np.int32)
    u = x-i.astype(np.float32)
    v = y-j.astype(np.float32)
    best = np.full_like(x, 8)
    second = best.copy()
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            p = seeds[(i+dx)%len(seeds), (j+dy)%len(seeds)]
            d = (p[:,:,0]+dx-u)**2 + (p[:,:,1]+dy-v)**2
            second = np.minimum(second, np.maximum(best,d))
            best = np.minimum(best,d)
    return clip(1.24-(second-best)*38)


def scorch(x, y, grit, streak):
    # Rotate into the line of the fallen transport. The two sections straddle the gap.
    x,y = -.31*x+.95*y-1.6,-.95*x-.31*y
    y -= .25*x
    t = clip(((x+5)*12-(y-1.3)*3)/153)
    d = np.hypot(x+5-12*t, y-1.3+3*t)
    drag = clip(1.15-.37*d+.15*streak+.042*grit)
    radius = np.hypot(x+2, y-.5)
    angle = np.arctan2(y-.5, x+2)
    rays = .47*np.sin(29*angle)+.16*np.cos(61*angle)+.33*np.cos(18*angle)
    burn = clip(1.4-(radius-rays)/4.3+.14*streak+.036*grit)
    return np.maximum(drag,burn)


def tracks(x, y, dust):
    # Two short paired tread marks. Vary their width, curvature and wear.
    def tread(offset):
        d = np.abs(np.abs(offset)-.775)
        return clip((.121-d)*38)*(.72-.22*np.cos(d*139))
    a = tread(y+6.82-.018*(x+3)**2)*clip((10.2-np.abs(x+6))*.55)
    b = tread(x-9.83+.036*(y-7)**2)*clip((7.5-np.abs(y-6))*.52)
    return np.maximum(a,b)*clip(.69+dust*.39)


def create(folder, key, spec):
    color, _, scale = spec
    base = np.array(list(bytes.fromhex(color.lstrip("#"))), dtype=np.float32)
    rng = np.random.default_rng(60624)
    grids = {n:rng.standard_normal((n+1,n+1),dtype=np.float32)
             for n in (6,14,28,40,67,103,170,313,602,1172)}
    seeds = rng.random((61,61,2),dtype=np.float32)*.85+.075
    coord = (np.arange(SIZE,dtype=np.float32)+.5)/SIZE
    u = coord[None,:]
    x = (u-.5)*scale
    heights = np.empty((SIZE,SIZE),dtype=np.float32)
    pixels = np.empty((SIZE,SIZE,3),dtype=np.uint8)
    for row in range(0,SIZE,STRIP):
        section = slice(row,row+STRIP)
        v = coord[section,None]
        y = (.5-v)*scale
        n = {k:noise(grid,u,v) for k,grid in grids.items()}
        grain = rng.standard_normal((len(v),SIZE),dtype=np.float32)
        grit = n[1172]*.74+grain*.78
        clouds = n[14]+n[40]*.55+n[170]*.33+grit*.12
        patch = clip((n[28]+.28*n[103]+.15*n[602]+.057*grain-1.01)*6)
        oil = clip((n[67]+n[313]*.48+.18*grit-1.24)*1.3)
        stone = clip((grit-1.52)*2.65)
        dx = x*.53+.059*n[103]+.025*n[313]+.009*grit
        dy = y*.53+.062*n[67]+.031*n[170]+.016*n[602]+.003*grain
        crack = fractures(dx,dy,seeds)*clip(.56+n[40]*.55+.21*grit)
        # Fine erratic shoulder, sand blown into the depressions in the asphalt.
        edge = np.maximum(abs(x)*.49,abs(y)*.78)
        sand = clip((edge-24)*.107+.26*clouds+.17*n[6]+.113*n[602]+.042*grain)
        soot = scorch(x,y,grit,clouds)
        tire = tracks(x,y,clouds+.45*grit)
        weather = clouds*7.7+n[6]*4+grit*8.6+stone*15-oil*23
        asphalt = -9+weather-n[28]*4.5-26*patch-59*crack
        dusty = 48+weather*.68+n[103]*3
        # Worn intersection and connected tarmac, with broken edges fading into soil.
        street = np.minimum.reduce([abs(x+y*.28+.7)+y*0, abs(y+x*.22+6)+x*0,
                                    abs(y+23)+x*0,abs(x-23)+y*0,abs(y-14)+x*0])
        verge = clip((street-3.7)*1.6+grit*.17+n[313]*.24)
        value = (1-sand)*asphalt+sand*dusty-28*tire+verge*16
        for i in range(3):
            substrate = base[i]+value+sand*(6,2,-6)[i]
            pixels[section,:,i] = np.clip(substrate*(1-.69*soot)-soot*(2,3,4)[i],0,255)
        heights[section] = ((grit*.189+stone*.248-.84*crack-.34*patch)*(1-.54*sand)
                            +.24*n[602]+clouds*.38-tire*.07)
    surfaces.write(folder/("T_"+key+".png"),pixels)

    # Central differences read adjacent strips so normals have no horizontal seams.
    # Blender inverts the green channel for its tangent-space convention.
    for row in range(0,SIZE,STRIP):
        section = slice(row,row+STRIP)
        rows = np.arange(row,min(row+STRIP,SIZE))
        dx = np.roll(heights[section],1,1)-np.roll(heights[section],-1,1)
        dy = heights[rows-1]-heights[(rows+1)%SIZE]
        z = np.full_like(dx,2.4)
        mag = 127.5/np.sqrt(dx*dx+dy*dy+z*z)
        for i,channel in enumerate((dx,dy,z)):
            pixels[section,:,i] = channel*mag+127.5
    surfaces.write(folder/("T_"+key+"_N.png"),pixels)
    return True
