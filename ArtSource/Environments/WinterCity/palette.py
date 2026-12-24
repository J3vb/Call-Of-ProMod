"""Colours of the winter city, muted like our Crash."""

MATERIALS = dict(
    snow=("dfe5ea", "snow", 3), trodden=("c9ccce", "trodden", 6), ice=("b9cfda", "glass", 2),
    brick_red=("785f54", "masonry", 2.52), brick_dark=("66524b", "masonry", 2.52),
    gravel=("7e766e", "gravel", 3), setts=("6f6e6c", "setts", 3.4),
    stone=("a19d92", "ashlar", 2.4), curb=("8f8d86", "plaster", 2),
    render_ochre=("aa9b7c", "plaster", 4), render_rose=("a18c84", "plaster", 4),
    render_green=("8c9a86", "plaster", 4), render_grey=("a3a29b", "plaster", 4),
    soot_light=("77716a", "plaster", 3), soot=("4a4643", "plaster", 3), charred=("2f2a27", "wood", 1.6),
    paper_green=("8e9487", "paper", 1.8), paper_rose=("a69a93", "paper", 1.8),
    paper_blue=("8b9296", "paper", 1.8), paper_sand=("aba38f", "paper", 1.8),
    chalkwash=("b3aea1", "plaster", 3), mattress=("a59c8c", "cloth", 1), shop_wood=("4f5f56", "wood", 1.6),
    bread=("a5794a", "metal", 1.2),
    tile_dark=("55524e", "plain", 1), lampglass=("b9b7a4", "glass", 1), bark_dark=("4b423a", "wood", 1),
    brass=("8a744a", "metal", 1), leather=("4a3a2c", "plain", 1), tram_burnt=("5a4a42", "metal", 1.5),
    tram_roof=("6a6b68", "metal", 1.8), boards=("7b634a", "planks", 1.9), frame=("a8a396", "wood", 1.4), silt=("8c7a62", "wood", 1.5),
    dustyglass=("5d6a6c", "glass", 2), iron=("3f4143", "metal", 1.6), rusty=("5c4438", "metal", 1.5), steel=("74777a", "metal", 1.4),
    tram_red=("7d4a41", "enamel", 2.6), tram_cream=("cfc3a2", "enamel", 2.6), tram_floor=("4b4640", "planks", 1.2),
    enamel_blue=("50626f", "enamel", 1.8), enamel_green=("56665b", "enamel", 1.8), enamel_white=("cfd0ca", "enamel", 1.8),
    concrete=("9a978f", "plaster", 3), ash=("5a5653", "plaster", 2.4))


def apply(g):
    for name, (color, kind, scale) in MATERIALS.items():
        g.mat(name, "#"+color, kind, scale)
