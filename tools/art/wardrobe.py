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


# Wool coat and brimmed helmet, kept for a Second World War faction.
HERITAGE = dye(wool=(66, 60, 52), webbing=(84, 70, 48), canvas=(60, 56, 46))
