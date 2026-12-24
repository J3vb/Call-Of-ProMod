"""All models of the set, and how the pictures arrange them."""
from kit import MineKit
import props
import rails
import snow
import houses
import works


def kit():
    g = MineKit()
    works.build(g)
    rails.build(g)
    houses.build(g)
    snow.build(g)
    props.build(g)
    return g


def field(g, n=2, name="SnowField"):
    for i in range(-n, n+1):
        for j in range(-n, n+1):
            g.put(name, i*24, j*24)


def show(*items):
    def place(g):
        field(g)
        for item in items:
            g.put(*item)
    return place


def corner(g):
    """A sample corner for the pictures. It is not a map."""
    field(g)
    put = g.put
    put("WindingTower", -13, 16)
    put("ShaftHouse", -13, 16)
    put("EngineHouse", -13, 37.5)
    put("Chimney", 3, 38)
    put("SortingHall", 7, 21)
    put("ConveyorBridge", -7.9, 21, 1.95)
    put("ConveyorTrestleLow", -4, 21, .72)
    put("CoalBunker", 21, 25)
    for x in range(-28, 37, 8):
        put("Track_8m", x, 21)
    put("CoalWagon_Full", 4.5, 21, .1)
    put("CoalWagon_Empty", 12.6, 21, .1)
    put("BoxWagon", 25, 21, .1)
    for i in range(7):
        put("MineTrack_4m", -13, 11.5-i*4, 0, 90)
    put("MineCart_Coal", -13, 5.4, .19, 90)
    put("MineCart_Empty", -13, 3.5, .19, 90)
    put("MineLoco", -13, .4, .19, 90)
    put("MineCart_Tipped", -9.6, 6.5, 0, 70)
    for i, n in enumerate(("RowHouse_A", "RowHouse_B", "RowHouse_Open", "RowHouse_C")):
        put(n, 17, -12+i*6, 0, -90)
    put("RowHouse_Ruin", 17, 12.2, 0, -90)
    for y in (-12, -4, 4, 12):
        put("SnowRoad_8m", 7.5, y, 0, 90)
    put("Lorry", 7.6, 5.5, .02, -84)
    put("YardLamp", 11.6, 2, 0, -90)
    put("YardLamp", 3.2, -8, 0, 90)
    put("TelegraphPole", 2.6, 9, 0, 90)
    put("CoalHeap_Large", -3.6, 14)
    put("CoalHeap_Small", -7.8, 11)
    put("PitProps_Stack", -5.6, 4.6, 0, 80)
    put("Sandbags_3m", -1.2, 1.2, 0, 8)
    put("Crate_Stack", 1.2, 4, 0, 20)
    put("CableDrum", -3.2, 7.6, 0, 40)
    put("OilDrum_Group", 1.8, 10.6)
    put("Brazier", -1.2, -1.6)
    put("HandCart", -5.6, -1.6, 0, 60)
    put("SnowBank_4m", 3.4, -2.6, 0, 88)
    put("SnowBank_4m_B", 3.3, 2.2, 0, 92)
    put("SnowHeap_Medium", -8.2, -1.4)
    put("SnowHeap_Small", 12.2, 8.6)
    put("Sign_Shaft", -9.8, 1.4, 0, 30)
    for x, y, n, a in ((-24, 26, "Spruce_Tall", 0), (-27, 14, "Spruce_Tall", 90), (-23, 8, "Spruce_Small", 40), (-26, 38, "Spruce_Tall", 200), (30, 36, "Spruce_Tall", 20), (25, 42, "Spruce_Tall", 60), (34, 14, "BareTree", 0), (-20, 0, "BareTree", 80), (13, 44, "Spruce_Tall", 140)):
        put(n, x, y, 0, a)


VIEWS = dict(
    corner=dict(place=corner, cams=[((1.6, -15, 1.9), (0, 12, 6.2), 20), ((38, -26, 26), (-2, 16, 4), 26)],
                lamps=((10.6, 2, 4.4, 120), (4.2, -8, 4.4, 120), (-1.2, -1.6, 1.2, 40), (7, 21, 3.4, 60))),
    dusk=dict(place=corner, mood="dusk", cams=[((1.6, -15, 1.9), (0, 12, 6.2), 20)],
              lamps=((10.6, 2, 4.4, 320), (4.2, -8, 4.4, 320), (-1.2, -1.6, 1.2, 110), (7, 18, 3.4, 160), (-13, 33, 5, 300), (-13, 13, 3.6, 120))),
    tower=dict(place=show(("WindingTower", 0, 0)), cams=[((-15, -17, 1.8), (1.2, 2.5, 10.6), 24)], ratio=1.15),
    engine=dict(place=show(("EngineHouse", 0, 0)), cams=[((-9, -13.5, 1.8), (.4, 0, 3.7), 24), ((4.9, -3.2, 1.75), (-1.6, 1.4, 1.9), 17)],
                lamps=((-3, 0, 4.6, 160), (3, 0, 4.6, 160))),
    lamphouse=dict(place=show(("LampHouse", 0, 0)), cams=[((-7, -9.5, 1.75), (.2, 0, 2.2), 24), ((-3.9, -2.2, 1.7), (1.5, 1.4, 1.2), 17)],
                   lamps=((0, 0, 3.1, 90), (-2.6, .4, 3.1, 60))),
    shaft=dict(place=show(("WindingTower", 0, 0), ("ShaftHouse", 0, 0), ("ShaftCage", .65, 0, .08)), cams=[((-5.5, -10, 1.75), (.3, 0, 3), 24)]),
    sorting=dict(place=show(("SortingHall", 0, 0), ("ConveyorBridge", -15.1, 0, 1.0), ("ConveyorTrestleLow", -8, 0, 0), ("ConveyorTrestleLow", -14, 0, -1.1)),
                 cams=[((-9, -17.5, 1.8), (-1, 0, 4.9), 22)]),
    belt=dict(place=show(("ConveyorLow", 0, 0)), cams=[((-3.6, -5.6, 1.7), (.1, 0, .5), 26)]),
    bunker=dict(place=show(("CoalBunker", 0, 0)), cams=[((-7.5, -10.5, 1.75), (0, 0, 3.4), 22)]),
    carts=dict(place=show(*[("MineTrack_4m", x, 0) for x in (-6, -2, 2, 6)], ("Turntable", 0, 2.6), ("MineTrack_Curve", 8, 0), ("MineCart_Coal", -1.8, 0, .19), ("MineCart_Empty", .1, 0, .19),
                         ("MineLoco", 2.9, 0, .19, 180), ("MineCart_Tipped", -.2, -2.6, .0, 12)),
               cams=[((-3.6, -6.2, 1.7), (.55, -.6, .75), 28)]),
    wagons=dict(place=show(*[("Track_8m", x, 0) for x in (-16, -8, 0, 8, 16)], *[("Track_8m", x, 5) for x in (-16, -8, 0, 8, 16)], ("BufferStop", 7.4, 0, .1),
                          ("CoalWagon_Full", -5.3, 0, .1), ("CoalWagon_Empty", 2.6, 0, .1), ("BoxWagon", -5, 5, .1), ("FlatWagon_PitProps", 3.6, 5, .1)),
                cams=[((-11, -9.5, 2.6), (-.9, 1.6, 1.7), 24), ((-9.5, 14, 2.2), (0, 4, 1.6), 24)]),
    street=dict(place=show(("RowHouse_A", -6, 0), ("RowHouse_B", 0, 0), ("RowHouse_C", 6, 0)), cams=[((-10.5, -15, 1.75), (-.4, -1, 4), 22), ((9, 14, 2.6), (1, 1, 3.6), 21)]),
    house=dict(place=show(("RowHouse_Open", 0, 0)), cams=[((-6, -10, 1.75), (0, 0, 3.6), 23), ((-.2, -3.1, 1.7), (1.2, 2.6, 1.6), 15), ((.2, -3., 4.55), (-1.5, 2.4, 4), 15)],
               lamps=((.2, -1.4, 2.3, 90), (.2, 2.2, 2.3, 80), (-1.4, -1.6, 5.3, 90), (.4, 2, 5.3, 70))),
    ruin=dict(place=show(("RowHouse_Ruin", 0, 0)), cams=[((6.4, -9, 1.75), (-.2, 0, 2.5), 24)]),
    yard=dict(place=show(("YardWall_4m", -4, 0), ("YardWall_Broken", 0, 0), ("YardWallHigh_4m", 4, 0), ("Shed", -3.6, 3.2), ("Privy", -.6, 3.4), ("PicketFence_3m", -4.8, -2.4), ("PicketFence_3m", -1.7, -2.4), ("BoardFence_4m", 3.2, 3.6)),
              cams=[((-6.4, -7.6, 2.1), (-.3, .6, .95), 24)]),
    snow=dict(place=show(("SnowHeap_Small", -4.6, -.6), ("SnowHeap_Medium", -1.6, .2), ("SnowHeap_Large", 4, 1.6), ("SnowBank_4m", -1.2, -3), ("BoardFence_4m", -5.6, 4), ("SnowDrift_4m", -5.6, 3.95),
                         ("CoalHeap_Small", 2.6, -2.7), ("CoalHeap_Large", 9.8, 1)),
              cams=[((-6.6, -9.5, 2.3), (.9, 0, .7), 25)]),
    trees=dict(place=show(("Spruce_Tall", 3.2, 4), ("Spruce_Small", -.2, 1), ("BareTree", -4, 3), ("Bush", -1.7, -1.6), ("Spruce_Small", 5.6, 1.4, 0, 100), ("Spruce_Tall", 8, 7, 0, 70)),
               cams=[((-3.4, -10.5, 1.75), (1, 2, 4), 22)]),
    cover=dict(place=show(("Sandbags_3m", -4.6, -.4), ("Sandbags_Curve", -1.2, .9), ("Crate_Stack", -3.7, 2.4), ("PitProps_Stack", 2.4, 2.2, 0, 20), ("PipeStack", 5.8, 1.6, 0, 60), ("OilDrum_Group", 1.8, -.8), ("PowderCrates", 4.2, -1.2, 0, 15), ("PitProps_Loose", -.6, -2.2, 0, 10), ("Crate", -2.4, -2.4, 0, 20)),
               cams=[((-4.2, -7.4, 2), (.6, .2, .7), 24)]),
    gear=dict(place=show(("CableDrum", -3.6, 1.4, 0, 25), ("HandCart", -1.3, .3, 0, -15), ("Sledge", -3.2, -1.6, 0, 10), ("YardLamp", .8, 2), ("TelegraphPole", 5.4, 4), ("WaterPump", 1.9, .5), ("Bench", 3.6, 1.6), ("Sign_Halt", 3.1, -1.2, 0, -8), ("Sign_Shaft", -5.6, .8, 0, -5), ("Brazier", .9, -1.5)),
              cams=[((-2.8, -7.6, 1.9), (0, 0, 1.45), 22)], lamps=((.8, 1, 4.4, 60), (.9, -1.5, 1.2, 25))),
    walkway=dict(place=show(("SteelStair_3m", -6, 0), ("Gantry_4m", 0, 0), ("Gantry_4m_NoLegs", 4, 0), ("Gantry_4m", 8, 0)), cams=[((-6, -7, 1.75), (0, 0, 2), 22)]),
    lorry=dict(place=show(("Lorry", 0, 0), *[("SnowRoad_8m", x, 0) for x in (-8, 0, 8)]), cams=[((5.3, -5, 1.7), (-.1, 0, 1), 26)]),
    chimney=dict(place=show(("Chimney", 0, 0)), cams=[((-9, -16, 1.8), (0, 0, 13.6), 20)], ratio=1.15),
)
