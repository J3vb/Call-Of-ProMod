"""Team wardrobes. Dyes multiply a shared atlas tile through the FieldWear colours."""

UNDYED = (1.0, 1.0, 1.0)

# Average sRGB of the woven atlas tiles. Keep in step with textures.FABRICS.
CLOTH = {
    "wool": (150, 146, 136), "twill": (176, 158, 128), "webbing": (152, 135, 104),
    "canvas": (158, 142, 112), "glove": (112, 100, 80), "scarf": (178, 162, 140),
    "leather": (83, 55, 41),
}


def _linear(value):
    value /= 255
    return value / 12.92 if value <= .04045 else ((value + .055) / 1.055) ** 2.4


def dye(**targets):
    """Dye tiles toward an sRGB target. Vertex colours can only darken a tile."""
    return {tile: tuple(min(1.0, _linear(to) / _linear(base))
                        for to, base in zip(target, CLOTH[tile]))
            for tile, target in targets.items()}


# Light desert cloth and a covered round helmet against dark layers and a red
# head wrap. The pair stays distinct in shade and at the size of a far target.
MARINE = dye(glove=(92, 80, 62), wool=(148, 130, 100), webbing=(140, 122, 92))
MILITIA = dye(wool=(58, 57, 58), webbing=(88, 80, 56), canvas=(82, 78, 55),
              glove=(44, 41, 38), leather=(42, 34, 30))
MILITIA_TROUSERS = MILITIA | dye(wool=(74, 63, 52))
MILITIA_GEAR = MILITIA | dye(wool=(88, 84, 60))
# Wool coat and brimmed helmet, kept for a Second World War faction.
HERITAGE = dye(wool=(66, 60, 52), webbing=(84, 70, 48), canvas=(60, 56, 46))
