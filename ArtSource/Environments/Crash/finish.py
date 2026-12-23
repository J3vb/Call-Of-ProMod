"""How shiny each Crash material is. Used by Blender and Unreal, and free of both."""

KINDS = {"glass": .14, "metal": .5, "tarp": .58, "paint": .3}
# Burnt, rusted and dusty metal stays dull. Bare or varnished parts catch more light.
SPECIAL = {
    "rust": .78, "carbonised": .85, "h_ash": .85, "h_char": .85, "h_heat": .7, "h_sear": .8, "h_ink": .64,
    "dustyglass": .3, "brightwork": .24, "h_rim": .34, "h_alloy": .42, "h_skin": .42, "wire": .6,
}


def roughness(key, kind):
    return SPECIAL.get(key, KINDS.get(kind, .9))
