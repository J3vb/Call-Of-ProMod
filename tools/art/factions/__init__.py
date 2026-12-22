"""One file per extra faction. The file name is the outfit name, such as FieldSAS.py.

A faction module defines build(g) and fills the five groups Body, Arms, Helmet,
Vest and Gear. See docs/art/README.md. Keep this file free of Blender imports,
because the Unreal helpers read the list too.
"""
from importlib import import_module
from pathlib import Path

CORE = ("FieldModern", "FieldHeritage")
EXTRA = tuple(sorted(path.stem for path in Path(__file__).parent.glob("Field*.py")))
OUTFITS = CORE + EXTRA


def build(name, g):
    import_module(f"factions.{name}").build(g)
