"""One file per extra faction. The file name is the outfit name, such as FieldSAS.py.

A faction module defines build(g) and fills the five groups Body, Arms, Helmet,
Vest and Gear. See docs/art/README.md. Keep this file free of Blender imports,
because the Unreal helpers read the list too.
"""
from importlib import import_module
from pathlib import Path

CORE = ("FieldModern", "FieldHeritage")
# Core outfits that call finishes.baked and carry their own texture set.
BAKED = CORE
# Extra headgear per core outfit, one for each class that does not wear the default.
# Every entry is a module SKM_<outfit>_Helmet<name> with a 1024 set T_<outfit>_<name>.
HEADS = {
    "FieldModern": ("SpecOps", "Demolitions", "Sniper"),
    "FieldHeritage": ("Assault", "Beret"),
}
EXTRA = tuple(sorted(path.stem for path in Path(__file__).parent.glob("Field*.py")))
OUTFITS = CORE + EXTRA


def build(name, g):
    import_module(f"factions.{name}").build(g)


def skinned(name):
    """A faction with SKIN = True has its own baked texture set, T_<name>_BC/N/ORM."""
    if name not in EXTRA:
        return name in BAKED
    return "\nSKIN = True" in (Path(__file__).parent / f"{name}.py").read_text(encoding="utf-8")
