"""Every model of the set with its camera: yaw, pitch, lens, zoom."""
import buildings
import defences
import rubble
import street
import tram
import walls

MODELS = dict(
    WallBroken=(walls.broken, (28, 9, 40, 1.0)),
    WallWindow=(walls.windowed, (-26, 9, 40, 1.0)),
    WallCorner=(walls.corner, (35, 12, 40, 1.0)),
    FlatCorner=(buildings.flat_corner, (34, 9, 32, 1.05), (12, 30, 34, 1.0)),
    ShopCorner=(buildings.shop, (32, 8, 32, 1.05), (20, 40, 34, 1.0)),
    FacadeStanding=(buildings.facade, (30, 7, 34, 1.0), (152, 14, 34, 1.0)),
    GateHouse=(buildings.gatehouse, (-28, 9, 34, 1.0), (152, 24, 34, 1.0)),
    RubbleSmall=(rubble.small, (25, 18, 45, 1.0)),
    RubbleMedium=(rubble.medium, (25, 16, 45, 1.0)),
    RubbleLarge=(rubble.large, (25, 14, 42, 1.0)),
    FloorSlab=(rubble.floor_slab, (40, 14, 42, 1.0)),
    BeamHeap=(rubble.beams, (25, 18, 45, 1.0)),
    ShellCrater=(rubble.crater, (20, 28, 45, 1.0)),
    TankHedgehog=(defences.hedgehog, (20, 10, 50, .9)),
    TankBlock=(defences.block, (30, 14, 50, .9)),
    Barricade=(defences.barricade, (22, 11, 45, 1.0)),
    LampStanding=(street.lamp_standing, (15, 5, 50, 1.0)),
    LampBent=(street.lamp_bent, (15, 9, 45, 1.0)),
    Fountain=(street.fountain, (15, 13, 42, 1.0)),
    Bench=(street.bench, (28, 14, 50, .95)),
    AdvertColumn=(street.advert, (0, 7, 50, 1.0)),
    TreeBare=(street.tree_bare, (15, 6, 45, 1.0)),
    TreeBroken=(street.tree_broken, (15, 9, 45, 1.0)),
    Kiosk=(street.kiosk, (28, 9, 45, 1.0)),
    SnowDrift=(street.drift_wall, (25, 14, 50, .95)),
    SnowBank=(street.bank, (25, 14, 50, .95)),
    TramWreck=(tram.tram, (28, 8, 40, 1.0), (-30, 14, 38, 1.0)),
    TramRails=(tram.rails, (35, 20, 42, 1.0)),
    TramRailsBroken=(tram.rails_broken, (25, 20, 42, 1.0)),
    TramPole=(tram.pole, (45, 4, 45, 1.0)),
    TramStop=(tram.stop, (26, 9, 42, 1.0)),
)
