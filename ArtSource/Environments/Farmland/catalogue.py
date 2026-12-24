"""Every module of the set, and the preview scenes that show it."""
import barns
import houses
import machines
import nature
import props

MODULES = (houses, barns, machines, props, nature)


def build(g, wanted=None):
    for module in MODULES:
        module.build(g)
    if wanted is not None:
        for name in list(g.parts):
            if name not in wanted:
                del g.parts[name]
        g.order = [n for n in g.order if n in g.parts]


PARTS = dict(FarmhousePlaster=("Walls", "Floors", "Roof"), FarmhouseWood=("Walls", "Floors", "Roof"),
             BarnTimber=("Walls", "Loft", "Roof"), Workshop=("Walls", "Roof"))


def house(name, x, y, yaw=0, roof=True):
    return [(f"{name}_{p}", x, y, yaw) for p in PARTS[name] if roof or p != "Roof"]


VIEWS = [
    dict(name="houses", place=[*house("FarmhousePlaster", -7, 4, 14), *house("FarmhouseWood", 7.5, 3, -18)],
         eye=(0, -19, 2.6), look=(0, 3, 3.6), lens=24),
    dict(name="houses_back", place=[*house("FarmhousePlaster", 7, 0, 160), *house("FarmhouseWood", -8, 0, 205)],
         eye=(0, -20, 5), look=(0, 0, 3), lens=26),
    dict(name="ruin", place=[("CottageRuin", 0, 0, 20)], eye=(5, -10, 2.2), look=(0, 0, 1.5), lens=26),
    dict(name="barn", place=[*house("BarnTimber", 0, 0, 38)], eye=(-6, -19, 2.4), look=(0, 0, 3.6), lens=25),
    dict(name="barn_inside", place=[*house("BarnTimber", 0, 0)], eye=(-6.4, 2.6, 1.7), look=(3, -1.4, 2.0), lens=18, exposure=2.6),
    dict(name="yard", place=[("HayShelter", -9, 7, 20), *house("Workshop", 3.5, 4, -8), ("WoodShed", -1.9, -1.5, 25), ("ChickenCoop", 5.6, -4, -20),
         ("Outhouse", 10, 0, -30)], eye=(-1, -15, 2.6), look=(1.4, 2, 1.7), lens=25),
    dict(name="greenhouses", place=[("GreenhouseGlass", 5, 3, 62), ("GreenhouseTunnel", -4.5, 4, 110), ], eye=(0, -9, 2.4), look=(.4, 3, 1.5), lens=22),
    dict(name="silos", place=[("SiloSteel", -5, 2, 10), ("SiloConcrete", 1, 5, 5), ("FeedHopper", 5, 1, 0), ("RootCellar", 4.2, -5, 15)], eye=(0, -17, 2.2), look=(0, 0, 4.3), lens=22, ratio=.7),
    dict(name="farmhouse_inside", place=house("FarmhousePlaster", 0, 0), eye=(-4.9, -3.2, 1.95), look=(-1.6, 3, 1.6), lens=18, exposure=3.4),
    dict(name="tractors", place=[("TractorRed", -3.2, 2.4, 40), ("TractorCab", 1.0, 1.4, 38), ("TractorWreck", 4.9, 1, 60)], eye=(-.6, -7.2, 1.8), look=(.6, 0, 1.0), lens=25),
    dict(name="combine", place=[("Combine", 0, 0, 40), ("FarmTruck", 5.2, -1.5, 40)], eye=(-1.8, -9.5, 2.0), look=(1.4, 0, 1.3), lens=25),
    dict(name="implements", place=[("TrailerFlat", -2.6, 3, 20), ("WoodenCart", 2.4, 2.4, 30), ("Plough", -3.3, -1.2, 60), ("Harrow", 0, -1, 40), ("SeedDrill", 5.6, 1.6, 55), ("Wheelbarrow", 2.4, -1.6, 50)],
         eye=(.2, -7.2, 2.5), look=(.6, .6, .5), lens=24),
    dict(name="fences", place=[("FencePlank", -4.6, 3.4), ("FencePlankBroken", -1.5, 3.4), ("FenceWire", 2.2, 3.4), ("GateOpen", 6.6, 3.6), ("StoneWall", -2.6, -.4, 6),
         ("StoneWallBroken", .5, -.1, 4), ("StonePillar", 2.6, -.1), ("FencePicket", 4.8, .3, -10)], eye=(.9, -5.6, 2.9), look=(.9, 1.2, .3), lens=21),
    dict(name="hay", place=[("HayBale", .4, -1.2, 25), ("HayBaleStack", 3.2, .8, -12), ("HayRoundBale", -2.8, .4, 30), ("HayRoundBale", -1.1, 1.6, 75), ("HayPile", -4.8, 1.8)],
         eye=(-.4, -6.2, 1.7), look=(-.5, 0, .7), lens=25),
    dict(name="clutter", place=[("Trough", -4.4, .6, 15), ("MilkCans", -2.6, -1.4), ("Sacks", -.9, -.9, 20), ("BarrelPlastic", .5, .3), ("RainBarrel", 1.3, .6), ("FruitCrates", 2.2, -1.2, -15),
         ("WoodPile", 4.8, 1.2, -20), ("ChoppingBlock", 4.2, -1.1), ("TyreStack", -2.3, 1.2), ("Beehives", -.7, 2.8), ("DogHouse", 2.6, 2.3, 25)], eye=(.1, -6.6, 2.3), look=(.1, .3, .4), lens=24),
    dict(name="clutter2", place=[("Scarecrow", -4.0, 1), ("Well", -1.7, .8, 20), ("HandPump", .1, -.6, 20), ("GardenTools", 1.2, .6), ("Clothesline", 4.0, 2.4, 20), ("CompostHeap", 3.2, -.6, 30), ("SignPost", -3.3, -1.0, 10),
         ("PowerPole", -6, 9)], eye=(0, -6.2, 1.9), look=(0, .4, 1.2), lens=23),
    dict(name="furniture", place=[("Stove", -3.5, .9, 10), ("Table", -1.5, -.2, 8), ("Chair", -1.9, -1.1, 190), ("Chair", -1.0, .8, 8), ("Bed", 1.0, .2, 65), ("Dresser", .1, 2.2), ("ShelfJars", 2.6, 1.9, -8), ("Workbench", 4.2, .3, -30)],
         eye=(.1, -5.4, 2.1), look=(.2, .3, .7), lens=25),
    dict(name="stream", ground=-2.5, place=[("StreamStraight", 0, 0, 90), ("StreamStraight", 0, 8, 90), ("StreamStraight", 0, 16, 90), ("StreamStraight", 0, 24, 90), ("FootBridge", 0, 1.5, 90), ("RoadBridge", 0, 8.5, 90), ("StreamRamp", 0, -7, 270),
         *[("GroundTile", s*(7+8*k), -6+8*j) for s in (-1, 1) for k in range(5) for j in range(5)], *[("GroundTile", -32+8*k, 32+8*j, 0, -.01) for k in range(9) for j in range(6)],
         ("TrackStraight", -8, 8.5), ("TrackStraight", 8, 8.5), ("BushRound", 4.6, 3), ("Reeds", -1.4, 4.2, 90, -.9), ("CulvertPipe", 5.5, -1.5, 30), ("RockCluster", -4.6, 2.5)],
         eye=(3.6, -7.5, 3.4), look=(-.2, 4, -.4), lens=22),
    dict(name="trees", place=[("TreeOakLarge", -5, 3), ("TreeOakSmall", 1.2, 5), ("TreeBirch", 6.4, 3.5), ("TreePoplar", 11, 9), ("TreeApple", 3.4, -1.5), ("TreeDead", -11.5, 5), ("LogFallen", -1.8, -4.6, 12), ("TreeStump", 1.4, -4.2), ("TreePoplar", 14.5, 10, 100)],
         eye=(0, -16, 2.0), look=(.4, 0, 4.4), lens=22),
    dict(name="hedges", place=[("HedgeStraight", -4.6, 3), ("HedgeGap", -.7, 3), ("HedgeCorner", 4.0, 2.6), ("HedgeLow", -3.4, .3, 8), ("BushRound", 2.0, .2), ("BushLow", .0, -.9), ("BushTall", 4.6, .2), ("Nettles", -1.3, .9)],
         eye=(.4, -5.4, 1.8), look=(.5, 1.6, .8), lens=22),
    dict(name="crops", place=[("CornBlock", -4.6, 2.4), ("CornBlock", -2.5, 2.4), ("CornRow", -.1, 2.9), ("Sunflowers", 2.4, 2.5), *[("WheatPatch", 4.6+2*i, 1.6+2*j) for i in range(2) for j in range(2)], ("CabbageRow", -2.6, -.6, 5), ("PumpkinPatch", .3, -.3), ("FieldFurrows", -7, -3.4)],
         eye=(.3, -5.2, 1.9), look=(.4, 1.6, .8), lens=22),
    dict(name="grass", place=[*[("GrassTall", -4.4+2*i, 1+2*j, 90*(i+j)) for i in range(2) for j in range(2)], *[("GrassTallDry", -.4+2*(i % 2), 1+2*(i//2), 90*i) for i in range(4)], *[("GrassFlowers", 3.6+2*(i % 2), 1+2*(i//2), 90*i) for i in range(4)],
         *[("GrassShort", -3+2*i, -1.6, 90*i) for i in range(4)], ("RockLarge", 5.4, -1.4), ("RockSmall", -4.6, -1.4)], eye=(.4, -5.6, 1.7), look=(.4, 1.2, .5), lens=22),
    # Everything together, to judge size and colour. Not a map.
    dict(name="together", place=[*house("FarmhousePlaster", -10, 13, 28), *house("BarnTimber", 11, 17, -28), ("SiloSteel", 21.5, 19), ("TractorRed", 2.6, 6.5, 25), ("TrailerFlat", 7.4, 5.4, 16),
         ("HayBaleStack", 7.2, 9.6, -20), ("HayRoundBale", -2.2, 9, 40), ("Well", -4.4, 6.4, 15), ("WoodPile", -13, 5.6, 28), ("StoneWall", -8.6, 2.4, 4), ("StoneWall", -5.6, 2.6, 4), ("StoneWallBroken", -2.6, 2.8, 4),
         ("FencePlank", 6.2, 1.6, -6), ("FencePlank", 9.2, 1.3, -6), ("FencePlankBroken", 12.2, 1, -6), ("TreeOakLarge", -19, 9), ("TreeApple", -7.6, 5.4), ("TreePoplar", 2, 34), ("TreePoplar", 6, 35, 90), ("TreePoplar", -3, 34, 40),
         ("TreeOakSmall", 25, 10), ("TreeBirch", -1.4, 24), ("BushRound", -11.2, 3.2), ("BushLow", 13.8, 2.6), ("Scarecrow", 17, 5, -10), ("PowerPole", 1.4, 15, 20), ("MilkCans", -.5, 6.2), ("Sacks", 5.0, 9.2, 30),
         ("TrackStraight", 0, -.1, 90), ("TrackStraight", 0, 7.9, 90), *[("GrassTall", -13+2*i, .4+.3*(i % 2), 90*i) for i in range(5)], *[("GrassFlowers", 4.6+2*i, -.4-.2*(i % 2), 90*i) for i in range(6)],
         *[("GrassTallDry", 14+2*i, 1+.8*(i % 2), 90*i) for i in range(4)], *[("GrassShort", -3.4-2*i, .6, 90*i) for i in range(2)]],
         eye=(1.2, -7.5, 1.9), look=(.6, 8, 2.6), lens=23),
]
