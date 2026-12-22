"""Skua. Short under-barrel launcher for the eastern rifles: grooved barrel, ring trigger, slim grip, steel bracket.

A separate part that hangs under a rifle. Space of the host rifle: Z 0 is its bore line, HOSTS says where the origin sits on each host.
28 cm long, after side views of the real GP-30. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))
from kit import rivet

HOSTS = dict(falcon=(25, 0, 7))
SIGHT = 4
EYE = -30
AXIS = -5.8
BONES = dict(magazine=(20, 0, AXIS), trigger=(7.2, 0, AXIS), muzzle=(25.8, 0, AXIS), support_l=(1, 0, AXIS - 3))


def build(g):
    centre = (0, 0, AXIS)
    # Barrel: thick wall, three dark grooves, narrow lip.
    rows = [(12.9, 2.3), (13.1, 2.42)]
    for a in (16.2, 19.6, 23.0):
        rows += [(a - .16, 2.42), (a - .12, 2.24), (a + .12, 2.24), (a + .16, 2.42)]
    rows += [(25.4, 2.42), (25.6, 2.34), (25.8, 2.2)]
    g.add(g.pipe(rows, 1.96, centre, 44, depth=11), "graphite", bevel=0)
    g.add(g.lathe([(15.0, 1.95), (15.1, 1.95)], centre, 28), "void", bevel=0)
    # Slim frame with a round window for the trigger finger.
    frame = g.plate([(-1.8, AXIS + 2.2, .3), (9.8, AXIS + 2.2), (9.8, AXIS - 1.9), (8.4, AXIS - 2.0, .6), (4.8, AXIS - 1.7, .8), (3.6, AXIS - .3, .8), (-1.8, AXIS + .4, .4)], 2.3)
    ring_ = g.rod((6.8, -3, AXIS + .15), (6.8, 3, AXIS + .15), 1.42, 32)
    g.cut(frame, ring_, g.plate([(3.6, AXIS + 1.6, .3), (5.2, AXIS + 1.6, .2), (4.9, AXIS + .3, .3), (4.2, AXIS + .3, .3)], 6))
    g.add(frame, "pewter", bevel=.12)
    for s in (-1, 1):
        for x, z in ((.6, 1.75), (3.0, 1.75), (9.1, 1.6), (9.1, -1.2)):
            rivet(g, x, AXIS + z, s, 1.15, .22, "steel")
    # Breech block with stepped cheeks and the locking pin.
    g.add(g.plate([(9.6, AXIS + 2.35, .2), (13.1, AXIS + 2.35, .2), (13.1, AXIS - 2.35, .3), (9.6, AXIS - 2.2, .4)], 3.6), "pewter", bevel=.16)
    for s in (-1, 1):
        cheek = g.plate([(10.3, AXIS + 1.7, .2), (12.6, AXIS + 1.7, .2), (12.6, AXIS - 1.7, .2), (10.3, AXIS - 1.7, .2)], .4, 1.9 * s)
        g.cut(cheek, g.plate([(11.2, AXIS + 1.2, .15), (11.6, AXIS + 1.2, .15), (11.6, AXIS - .6, .15), (11.2, AXIS - .6, .15)], .5, 2.2 * s))
        g.add(cheek, "pewter", bevel=.1)
        g.pin(11.4, AXIS - 1.15, s, 2.1, .3, "steel", slot=True)
    g.add(g.bar([(7.9, AXIS + 1.3), (7.5, AXIS + .5, .4), (7.1, AXIS - .2, .4), (6.4, AXIS - .7)], .8, .36), "steel", "trigger", bevel=.1)
    g.add(g.plate([(5.9, AXIS + 1.5, .2), (7.3, AXIS + 1.5, .2), (7.6, AXIS + 2.0, .2), (5.7, AXIS + 2.0, .2)], .4, 1.3), "steel", bevel=.08)
    # Slim grip with a waist.
    rows = [(AXIS + 1.9, 1.5, 3.2, 1.4), (AXIS + .9, 1.4, 3.1, 1.5), (AXIS - .6, .9, 2.35, 1.52), (AXIS - 2.4, .4, 1.95, 1.5), (AXIS - 4.4, -.1, 1.95, 1.55), (AXIS - 6.2, -.6, 2.1, 1.6), (AXIS - 7.0, -.7, 1.95, 1.5)]
    grip = lambda k=0: g.loft([g.pill(z, x, 0, a + k / 3, w + k, 2.9, 32) for z, x, a, w in rows], "z")
    g.add(grip(), "rubber", bevel=.12)
    for s in (-1, 1):
        for i in range(7):
            z = AXIS - 1.6 - i * .66
            g.add(g.meet(g.box((.8 + (z - AXIS) * .24, 1.5 * s, z), (2.4, 1, .22)), grip(.08)), "rubber", bevel=0)
    # Bracket: two scooped side plates around the gas block, joined by a floor and a front clamp.
    for s in (-1, 1):
        side = g.plate([(13.3, AXIS + 1.9), (13.3, -.5, .2), (14.3, -.5, .2), (14.8, -1.7, .5), (18.4, -1.9, 1), (22.4, -.7, .8), (23.2, 1.1, .4), (25.4, 1.3, .3), (25.7, AXIS + 1.9)], .42, 1.45 * s)
        g.cut(side, *[g.rod((x, 0, z), (x, 4 * s, z), r, 18) for x, z, r in ((15.8, -2.75, .3), (18.2, -2.85, .3), (24.3, -.6, .55))])
        g.add(side, "pewter", bevel=.08)
        for x in (20.4, 21.8):
            rivet(g, x, -2.6, s, 1.66, .26, "steel")
    g.add(g.plate([(13.3, AXIS + 2.1), (13.3, AXIS + 2.75, .1), (25.6, AXIS + 2.75, .1), (25.6, AXIS + 2.1)], 2.9), "pewter", bevel=.06)
    clamp = g.box((24.3, 0, -.35), (1.9, 2.6, 2.6))
    g.cut(clamp, g.rod((20, 0, 0), (28, 0, 0), .74, 24))
    g.add(clamp, "pewter", bevel=.1)
    g.add(g.rod((13.8, -1.75, -1.0), (13.8, 1.75, -1.0), .26, 14), "steel", bevel=.05)
    # Sight arm on the left, rising towards the shooter.
    arm = g.plate([(23.6, .5, .2), (24.6, .7, .2), (24.6, 1.4, .3), (14.0, 4.5, .2), (13.6, 4.4, .2), (13.5, 3.7, .2)], .4, 1.95)
    g.cut(arm, g.plate([(15.2, 3.65, .1), (19.8, 2.3, .1), (19.9, 2.55, .1), (15.3, 3.9, .1)], .5, 2.15))
    g.add(arm, "steel", bevel=.06)
    g.pin(24.0, .95, 1, 2.12, .42, "steel", slot=True)
    g.add(g.plate([(13.6, 4.0), (14.2, 3.9), (13.9, 6.1, .2), (13.5, 6.1, .2)], .5, 2.0), "steel", "sight", bevel=.06)
    g.add(g.plate([(23.7, 1.1), (24.5, 1.1), (24.6, 2.4, .15), (24.3, 2.4, .15)], .36, 2.0), "steel", "sight", bevel=.05)
    slide = g.plate([(19.9, 2.2, .1), (21.2, 1.85, .1), (21.4, 2.7, .1), (20.1, 3.1, .1)], .7, 2.0)
    g.add(slide, "graphite", bevel=.08)
