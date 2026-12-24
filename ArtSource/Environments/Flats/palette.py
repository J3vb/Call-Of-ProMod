"""Materials. Shared names use the colours of Crash, own ones start with flats_."""
import district

OWN = {
    "concrete": ("9a988f", "cast", 3), "pebble": ("aaa594", "pebble", 3), "screed": ("96948b", "plaster", 3), "ochre": ("a4946d", "cast", 3),
    "teal": ("67827d", "cast", 3), "brickred": ("93604e", "cast", 3), "break": ("958f82", "break", 1.1),
    "rust": ("67473a", "metal", 1.2), "seal": ("3a3a37", "plain", 1), "roof": ("55534e", "ground", 14),
    "pooltile": ("9ab1b0", "ceramic", 1.5), "poolwhite": ("c9c8b9", "ceramic", 1.5), "poolblue": ("53778a", "ceramic", 1.5),
    "bathtile": ("bcc4b8", "ceramic", 1.5),
    "mint": ("93a795", "peel", 3), "doorred": ("7d4a3e", "peel", 2), "doorblue": ("5f737a", "peel", 2), "porcelain": ("c9c7bb", "stained", 1.6),
    "blue": ("7b8f95", "peel", 3), "roomwhite": ("c6c0ac", "peel", 3),
    "paper_a": ("b9a884", "paper", 3), "paper_b": ("9ba68f", "paper", 3),
    "lino": ("a58f6e", "lino", 2.4), "parquet": ("8c6d4b", "parquet", 1.6), "earth": ("8a806d", "earth", 3),
    "enamel": ("c6c2b4", "corroded", 2), "yellow": ("b39748", "corroded", 2), "steelblue": ("586c74", "corroded", 2),
    "signal": ("84503f", "corroded", 2), "green": ("6b7864", "corroded", 2), "grey": ("7d7f7b", "corroded", 2),
    "frame": ("bdb7a4", "wood", 1.2), "ply": ("a98d62", "wood", 2.4), "insulation": ("b9a765", "cloth", .8),
    "sand": ("a39272", "plaster", 2),
    "grass": ("7a745a", "cloth", 1.2), "pane": ("5f6f70", "glass", 1.5), "galv": ("8b8f8e", "metal", 1.6),
}


def build(g):
    district.palette(g)
    for name, (color, kind, scale) in OWN.items():
        g.mat("flats_"+name, "#"+color, kind, scale)
