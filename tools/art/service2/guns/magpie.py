"""Magpie. Semi-automatic service rifle: walnut stock, phosphate action, eight-round clip.

Proportions follow a public side view of the real M1 rifle, 1105 mm long. No marks or logos.
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from draft import Draft

SIGHT = 10
EYE = -14
BONES = {"sight": (0, 0, SIGHT), "bolt": (17, -1, 7), "magazine": (13, 0, 6), "trigger": (4.8, 0, 2), "support_l": (34, 0, 3), "muzzle": (81.1, 0, 7), "round": (9.5, 0, 7.5), "clip": (13, 0, 6)}
LOOSE = {"round": (-32.5, 0, -9.15), "clip": (-32.5, 0, -5.45)}


def build(g):
    d = Draft(g, 297, 57)
    # Stock: butt, semi grip, action bed and fore-end in one loft.
    stock = d.body([
        (9, 92, 216, 19, 2.6), (30, 90.5, 211, 21.5, 2.5), (80, 88, 194, 22.5, 2.4), (140, 86.5, 174, 21.5, 2.3),
        (195, 85, 157, 20, 2.2), (220, 85.5, 159, 19, 2.2), (234, 88.5, 161.5, 18.5, 2.2), (247, 91.5, 161, 18.5, 2.2),
        (256, 90, 149, 19, 2.3), (268, 84, 137, 19.8, 2.4), (283, 74, 125, 21.5, 2.7), (298, 65.5, 116.5, 23.5, 3.2),
        (312, 65, 113.5, 24.5, 3.6), (395, 64, 115.5, 25.5, 3.6), (477, 63, 119, 26, 3.4), (520, 62, 115, 25.5, 3.2),
        (560, 61.5, 110, 24.5, 3), (650, 61, 103, 22.8, 2.8), (720, 61, 96, 21.5, 2.6), (751, 61, 92, 20.8, 2.6)], soften=2)
    g.cut(stock, d.box(306, 512, 40, 80, -17.5, 17.5), d.box(312, 398, 100, 130, -8, 8), d.box(398, 477, 100, 130, -12.5, 12.5))
    g.cut(stock, d.slot(500, 660, 45, 66, -40, -19.5))
    g.add(stock, "oiled", bevel=.05)
    g.add(d.body([(2.5, 91, 214, 18.5, 2.6), (6, 90.5, 217.5, 20, 2.6), (9.6, 91, 217.5, 20, 2.6)], step=4), "phosphate", bevel=.05)
    for v in (112, 190):
        g.add(g.lathe([(d.X(1.6), .42), (d.X(4), .42)], (0, 0, d.Z(v)), 16), "worn", bevel=.02)
    # Receiver: tapered heel, side walls that rise to the ring, open action.
    receiver = d.plate([(302.5, 70), (305, 52, 2), (336, 47.5, 10), (350, 43.5, 6), (378, 43), (396, 43.5), (410, 45.5, 8), (458, 45.5, 14), (490, 38.5, 5),
                        (500, 36.3, 3), (517, 36.3, 1), (523.5, 46, 1), (523.5, 78), (302.5, 78)], 38)
    g.meet(receiver, d.body([(290, 33, 100, 15, 3), (322, 33.5, 100, 18, 3.6), (520, 33.5, 100, 19, 3.6), (530, 33.5, 100, 19, 3.6)], step=60, n=44))
    g.cut(receiver, d.slot(376, 498, 20, 74, -9.8, 9.8))
    g.cut(receiver, d.box(380, 476, 36, 50, -30, -9))
    # Clip guide: a round bite out of the ring and two bolt lug recesses.
    g.cut(receiver, d.turn([(480, 9), (505, 9)], 36, 28))
    for s in (-1, 1):
        g.cut(receiver, d.plate([(484, 20), (494, 20), (494, 50, 3), (484, 50, 3)], 4, 11 * s))
    g.add(receiver, "phosphate", bevel=.07)
    # Saddle of the rear sight, bridging the bolt.
    saddle = d.plate([(347.5, 47), (348, 36, 7), (354, 29, 7), (366, 28.4, 5), (378, 32.5, 8), (394, 33.5, 2), (408, 42.5, 2), (408, 46), (347.5, 46)], 26.4)
    g.cut(saddle, d.turn([(330, 7.2), (367, 7.2), (371, 6)], 27.5, 40), d.turn([(376, 10), (430, 10)], 53, 28))
    g.add(saddle, "phosphate", bevel=.10, segments=3)
    g.add(d.box(384, 494, 71, 73, -10, 10), "void", bevel=0)
    # Bolt with its cam lug, extractor and firing pin channel. Charging handle on the right.
    bolt = d.turn([(378, 7.6), (384, 8.6), (478, 8.6), (480, 9.2), (496, 9.2)], 52.5, 32)
    g.cut(bolt, d.slot(400, 446, 36, 46.5, -3.4, 3.4), d.box(481, 500, 40, 46, 2.5, 5.5))
    g.add(bolt, "worn", "bolt", bevel=.04)
    g.add(d.plate([(474, 44, 2), (493, 44, 2), (493, 55, 2), (474, 55, 2)], 14, -11), "worn", "bolt", bevel=.08)
    g.add(d.plate([(383, 47.5, 1), (474, 47.5), (474, 53.5), (383, 53.5, 1)], 3.4, -19), "phosphate", "bolt", bevel=.1, segments=3)
    rod = d.plate([(456, 53, 1), (478, 53, 2), (638, 51.5, 1), (655, 60.5, 1), (638, 63, 1), (456, 63, 1)], 5, -22.8)
    g.add(rod, "phosphate", "bolt", bevel=.06)
    handle = d.body([(470, 43, 62, 5, 2.4), (476, 40.5, 63, 7, 2.6), (485, 41, 63, 7, 2.6), (498, 46, 63, 5, 2.4)], step=4)
    g.move(handle, (0, -2.75, 0))
    g.add(handle, "phosphate", "bolt", bevel=0)
    # Rear sight: tall round ears, knurled drums with a neck and a screw cap, ring aperture on a stalk.
    for s in (-1, 1):
        g.add(d.plate([(349, 49), (350, 31, 4), (355, 21, 9), (367, 20.5, 9), (374, 31, 5), (380, 45), (380, 49)], 3.4, 14.9 * s), "phosphate", bevel=.07)
        g.add(d.cross(361.5, 35.5, 16 * s, 18.6 * s, 9.2, 40), "phosphate", bevel=.03)
        drum = d.gear(361.5, 35.5, 18.4 * s, 28 * s, 10.6, 34, .55)
        g.meet(drum, g.move(g.lathe([(.6, .9), (1.88, .99), (1.96, 1.07), (2.7, 1.07), (2.81, .97), (2.9, .5)], n=40), (d.X(361.5), 0, d.Z(35.5)), (0, 0, 90 * s)))
        g.add(drum, "phosphate", bevel=0)
        g.pin(d.X(361.5), d.Z(35.5), s, 2.95, .46, "worn", slot=True)
    ring = d.turn([(356, 5), (357, 5.4), (359.4, 5.4), (360.4, 5)], 26.6, 40)
    g.join(ring, d.plate([(356.6, 30), (356.6, 44), (360, 44), (360, 30)], 3.6))
    g.cut(ring, d.turn([(340, 3.9), (380, 3.9)], 26.6, 32))
    g.add(ring, "phosphate", bevel=.04)
    # Barrel, gas cylinder and front sight.
    g.add(d.drill(d.turn([(500, 13), (540, 13), (760, 9.4), (950, 7.8), (1090, 7.2), (1091, 5.7), (1108, 5.6)], n=32), 1108, 3.8), "phosphate", bevel=.02)
    gas = d.turn([(958, 6.6), (962, 7.6), (1060, 7.6), (1062, 8.6), (1084, 8.6), (1086, 7.2), (1092, 7.2)], 72, 28)
    g.join(gas, d.plate([(1061, 46, 4), (1084, 46, 4), (1084, 76), (1061, 76)], 21))
    g.cut(gas, d.turn([(950, 7.0), (1100, 7.0)], 57, 28))
    g.add(gas, "phosphate", bevel=.06)
    g.add(d.box(1090, 1093, 71, 73, -6, 6), "void", bevel=0)
    for s in (-1, 1):
        ear = d.plate([(1060, 48), (1061, 33, 6), (1064, 24.5, 6), (1075, 24.5, 6), (1080, 36, 6), (1081, 48)], 2.6, 6.6 * s)
        g.add(ear, "phosphate", bevel=.05)
    g.add(d.box(1060, 1081, 43, 48.5, -8, 8), "phosphate", bevel=.05)
    g.add(d.plate([(1066, 46), (1067, 27), (1073, 27), (1076, 46)], 1.9), "black", bevel=.02)
    stack = d.plate([(1006, 77), (1020, 77), (1020, 82), (1022, 86, 1), (1003, 86, 1), (1006, 82)], 6)
    g.add(stack, "phosphate", bevel=.05)
    # Handguards wrap the barrel.
    rear = d.body([(519, 37, 64, 19.5, 2.4), (600, 38, 64, 19, 2.3), (700, 40, 64, 18.6, 2.2), (751, 41, 64, 18.4, 2.2)], step=40)
    g.cut(rear, d.box(500, 668, 50, 70, -40, -17))
    g.add(rear, "oiled", bevel=.05)
    g.add(d.body([(557.5, 36.6, 51, 20, 2.35), (568.5, 36.7, 51, 20, 2.35)], step=20), "worn", bevel=.04)
    front = d.body([(767, 42, 86, 18.8, 2.1), (860, 42.8, 84.5, 18, 2.1), (946, 44, 83, 17.2, 2.1)], step=40, n=32)
    g.cut(front, d.box(760, 950, 60.5, 61.5, -30, -14), d.box(760, 950, 60.5, 61.5, 14, 30))
    g.add(front, "oiled", bevel=.05)
    # Bands, ferrule and swivels.
    g.add(d.body([(751, 40, 93, 21.6, 2.5), (760, 40, 90, 21.4, 2.5), (761, 40, 87.5, 20, 2.2), (768, 40.5, 87, 19.8, 2.2)], step=9, n=32), "phosphate", bevel=.05)
    g.add(d.body([(946, 42.5, 84.5, 18.4, 2.1), (954, 43, 84.5, 18.2, 2.1), (956, 46, 82, 14, 2.1), (962, 47, 81, 13, 2.1)], step=8, n=32), "phosphate", bevel=.05)
    for u, v in ((752, 95), (84, 196)):
        g.add(d.plate([(u - 9, v - 6), (u + 9, v - 6), (u + 6, v + 5, 2), (u - 6, v + 5, 2)], 8), "phosphate", bevel=.08)
        for s in (-1, 1):
            g.add(g.rod((d.X(u), s * .4, d.Z(v)), (d.X(u + 8), s * 1.7, d.Z(v + 9)), .13, 10), "worn", bevel=0)
        g.add(g.rod((d.X(u + 8), -1.75, d.Z(v + 9)), (d.X(u + 8), 1.75, d.Z(v + 9)), .13, 10), "worn", bevel=0)
    # Trigger group, guard and floor plate.
    g.add(d.plate([(309, 111), (398, 111), (398, 117, 1), (309, 116, 1)], 15), "phosphate", bevel=.06)
    g.add(g.bar(d.L((310, 114), (312, 127, 8), (330, 142, 14), (356, 142, 12), (368, 128, 8), (370, 114)), 1.35, .24), "phosphate", bevel=.05)
    g.add(g.bar(d.L((346, 112), (341, 124, 9), (337, 134, 8), (345, 140)), .8, .34), "worn", "trigger", bevel=.07)
    safety = d.plate([(368, 116), (384, 116), (384, 134, 3), (370, 134, 3)], 4)
    g.cut(safety, d.cross(376.5, 127, -9, 9, 3.6, 16))
    g.add(safety, "phosphate", bevel=.06)
    floor = d.plate([(399, 111), (476, 111), (476, 121.5, 1.5), (399, 117.5, 1.5)], 24)
    g.cut(floor, d.plate([(404, 119, 1), (470, 122, 1), (470, 130), (404, 130)], 15))
    g.add(floor, "phosphate", bevel=.06)
    # The clip sits under the bolt and leaves the gun in the reload: eight rounds in two columns, held by a sheet-steel box.
    d.rounds("30-06", [(392, 67.4 + i * 10.3 + (5.1 if s > 0 else 0), 3.75 * s) for i in range(4) for s in (-1, 1)], "magazine", 16)
    # The second one is the empty clip that jumps out after the last shot.
    for bone in ("magazine", "clip"):
        clip = d.body([(390.4, 60.4, 110.4, 10.4, 5), (426, 60.4, 110.4, 10.2, 5)], step=60, n=40)
        g.cut(clip, d.body([(391.6, 61.3, 109.5, 9.6, 5), (430, 61.3, 109.5, 9.5, 5)], step=60, n=40), d.box(380, 440, 50, 63.4, -6.2, 6.2), d.box(380, 440, 107.4, 120, -6.2, 6.2))
        for s in (-1, 1):
            g.cut(clip, d.plate([(405, 70, 2), (432, 70), (432, 76), (405, 76, 2)], 6, 10 * s), d.plate([(405, 95, 2), (432, 95), (432, 101), (405, 101, 2)], 6, 10 * s))
            g.add(d.box(398, 425.6, 83.6, 87.4, 9.9 * s - .5, 9.9 * s + .5), "gunblue", bone, bevel=.03)
        g.cut(clip, d.turn([(380, 7), (395, 7)], 85.4, 28))
        g.add(clip, "gunblue", bone, bevel=.02)
    d.single("30-06", 392, 52, empty=True)
