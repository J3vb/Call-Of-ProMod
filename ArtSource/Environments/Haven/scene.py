"""Camera angles for single pictures, and a sample quay that shows the set together.

The sample is for looking at the models. It is no playable map and has no tested routes.
"""
LONG = (-.32, -1, .34)
EYES = {**dict.fromkeys(("Container40_Grey", "Container40_Red", "FlatTrailer", "Tug", "Crane", "Pipes_6m", "Office_Walls", "Shed_Walls"), LONG),
        "Container40_Tunnel": (-1, -1, .3), "Container20_Open": (1, -.8, .4), "Container20_Green": (1, -.8, .4),
        "Office_Stairs": (-.8, 1, .4), "SiteCabin": (-.5, -1, .3), "Tank_Large": (.5, -1, .3)}
WHOLE = {"Warehouse": ("Walls", "Floor", "Roof"), "Shed": ("Walls", "Floor", "Roof"),
         "Office": ("Walls", "Floor", "Upper", "Stairs", "Roof"), "Crane": ("Portal", "House", "Boom", "Hook")}
WATER = -1.15
VIEWS = {
    "overzicht": ((-46, -34, 27), (4, 14, 1), 30),
    "kade": ((-19.6, 2.6, 1.7), (2, 9.6, 4.9), 22),
    "loodsen": ((-1.4, 3.7, 5.2), (13, 20, 2.2), 24),
    "tanks": ((33.7, 6.6, 1.7), (39.8, 22, 5.0), 20),
    "kantoor": ((-9.6, 14.6, 1.7), (-19, 23.5, 3.3), 21),
    "binnen": ((9.2, 27.6, 1.75), (25, 20.5, 2.1), 18),
}


def building(g, name, x, y, yaw=0):
    for part in WHOLE[name]:
        g.put(f"{name}_{part}", x, y, 0, yaw)


def place(g):
    p = g.put
    for i in range(-14, 15):
        kind = "Quay_Steps" if i == 5 else "Quay_6m_Ladder" if i in (-5, 1) else "Quay_6m"
        p(kind, i*6, 0)
        p("CraneRail_6m", i*6, 4.8)
        p("CraneRail_6m", i*6, 11.2)
        if i % 2:
            p("Bollard", i*6+1.4, .85)
    p("Tug", 0, -2.75, WATER, 180)
    p("Buoy", -22, -17, WATER-.45)
    for i in range(4):
        p("Jetty_6m", 38, -4.2-6*i, -.1, 90)
    p("LifeRing", -13.6, 1.3)
    p("RopeCoil", -16.5, 2.3)
    p("Crane_Portal", -4, 8)
    for part in ("House", "Boom", "Hook"):
        p("Crane_"+part, -4, 8, 0, -62)

    building(g, "Warehouse", 17, 25)
    building(g, "Office", -17, 26)
    building(g, "Shed", 1, 28.5)
    p("SiteCabin", -30.5, 15.5, 0, 90)
    p("GateHouse", -33, 27, 0, 180)
    p("BarrierGate", -28.4, 27.4)
    p("PumpHouse", 45, 14.5, 0, -90)
    p("Canopy", -6, 40)

    for x, y, z, yaw, kind in (
            (-20, 9, 0, 0, "20_Red"), (-20, 9, 2.6, 0, "20_Ochre"), (-20, 12, 0, 0, "20_Green"), (-33, 7.6, 0, 80, "20_Tunnel"),
            (-26.5, 9.5, 0, 90, "20_Blue"), (7.5, 14.0, 0, 0, "20_Open"), (14.3, 14.3, 0, 0, "20_Ochre"), (14.2, 14.2, 2.6, 2, "20_Blue"),
            (27.5, 13.2, 0, 90, "40_Tunnel"), (-40, 10, 0, 90, "40_Red"), (-40, 10, 2.6, 90, "40_Grey"), (-43, 10, 0, 90, "40_Grey"),
            (30.6, 13.2, 0, 90, "40_Red"), (30.6, 13.2, 2.6, 90, "40_Grey"), (8, 41, 0, 0, "40_Red"), (22, 41, 0, 0, "40_Grey"),
            (8, 41, 2.6, 0, "40_Grey"), (36, 41, 0, 0, "40_Red"), (-22, 41, 0, 0, "40_Grey"), (-36, 41, 0, 0, "40_Red")):
        p("Container"+kind, x, y, z, yaw)
    p("TankContainer", 20.8, 14.2)
    p("Truck", -5.6, 15.8, 0, 12)
    p("FlatTrailer", 2.1, 17.5, 0, 12)
    p("Container20_Green", 4.2, 17.95, 1.27, 12)
    p("Forklift", 9.6, 18.0, 0, -65)
    p("BoxTruck", -24, 18.8, 0, 185)
    p("Truck_Burnt", 34.7, 3.6, 0, 28)
    p("Truck_White", -9, 40, 0, 0)

    for name, x, y, yaw in (
            ("PalletBoxes", 15.2, 17.2, 8), ("PalletSacks", 16.9, 17.6, -5), ("PalletStack", 24.0, 17.6, 80), ("Pallet", 18.6, 16.9, 30),
            ("DrumPallet", 25.6, 17.3, 0), ("CrateLarge", -11.7, 3.3, 14), ("CrateSmall", -10.1, 3.6, -20), ("CableReel", -21.6, 5.9, 65),
            ("TimberStack", -18.2, 18.9, 0), ("SteelCoil", 6.2, 3.2, 10), ("SteelCoil", 8.6, 3.0, -4), ("PipeStack", 15.5, 7.8, 4),
            ("BeamStack", 23.2, 7.0, -8), ("ConcreteBlocks", 30.9, 5.2, 80), ("ConcreteBlock", 28.8, 3.4, 15), ("Barrier", -16.2, 5.7, 8),
            ("Barrier", 2.6, 13.2, -5), ("BigBag", 22.0, 17.6, 12), ("BigBag", 23.0, 16.6, 40), ("LiquidTote", -14.9, 20.6, 0),
            ("Skip", -8.8, 21.6, 90), ("TyreStack", -10.4, 19.2, 0), ("Cone", -8, 12.9, 0), ("Cone", -1.7, 13.4, 0), ("Generator", 5.6, 23.2, 0),
            ("Gas_Cage", -2.6, 23.4, 0), ("Sign_Harbour", -27.5, 21.5, 0), ("LightMast", -23.2, 14.4, 0), ("LightMast", 25.2, 9.8, 0),
            ("LoadingDock", 17.5, 17.3, 0), ("Workbench", 1.5, 31.6, 0), ("Toolbox", 3.2, 31.5, 0), ("DrumPallet", -2.6, 30.5, 0),
            ("Rack_Loaded", 24.6, 28.8, 90), ("Rack_Loaded", 24.6, 25.8, 90), ("Rack", 24.6, 22.7, 90), ("Rack_Loaded", 17.8, 29.9, 0),
            ("CrateLarge", 16.4, 24.0, 10), ("PalletBoxes", 14.6, 21.8, 80), ("Pallet", 19.6, 21.4, 20), ("Desk", -20, 23.9, 180),
            ("Transformer", 40.5, 9.0, 0), ("SwitchCabinet", 42.3, 11.0, 90), ("Pump", 34.0, 10.0, 90), ("Vent_Unit", 36.2, 8.6, 0)):
        p(name, x, y, .08 if 8 < x < 26 and y > 19 or name == "Desk" or y > 30 else 0, yaw)
    p("Tank_Large", 40.5, 25)
    p("Tank_Large", 40.5, 38)
    p("Silo", 31.6, 25.0)
    p("Silo", 31.6, 29.4)
    p("Tank_Lying", 37.3, 14.6)
    p("Stack", 9, 35.4)
    p("Pipes_Riser", 32.7, 18.8)
    p("Pipes_Bridge", 37.2, 18.8)
    p("Pipes_Bridge", 43.2, 18.8)
    p("Walkway_Stairs", 27.8, 20.7, 0, 90)
    p("Walkway_4m", 27.8, 24.8, 0, 90)
    for i in range(-15, 17):
        x = i*3-.5
        p("Fence_3m_Hole" if i == -3 else "Fence_3m", x, 45)
    for i in range(5):
        p("Wall_Concrete_3m_Broken" if i == 2 else "Wall_Concrete_3m", 49, 2+i*3, 0, 90)
        p("Wall_Brick_4m", -47.5, 3+i*4, 0, 90)


LAMPS = [(17+x, 25, 4.0) for x in (-4, 4)]+[(-20+x, 26, z) for x in (0, 5.6) for z in (2.8, 6.0)]+[(1, 28, 3.4)]


def ground(plane):
    plane("quay", -.004, -51, 51, 1.4, 13)
    plane("tar", -.003, -51, 51, 13, 46)
    plane("tar", -.02, -400, 400, 1.4, 500)
    plane("Water", WATER, -500, 500, -500, 1)
