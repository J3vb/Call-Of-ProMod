"""Find the open window holes of Crash and write the panes that stand in them.

The houses are single meshes, so a pane that can break is no part of them. The game reads the list below and draws the
glass itself. Run this again after moving a house or an opening:

    python -B ArtSource/Environments/Crash/panes.py
"""
from contextlib import contextmanager
from math import cos, hypot, radians, sin
from pathlib import Path
import sys

sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "Wawa"))
import blocks
import district
import plaza
import town

TARGET = Path(__file__).resolve().parents[3] / "CallOfProMod/Source/CallOfProMod/Effects/Breaking/CrashPanes.inl"
CROWN = 2.6     # Top of every opening above its floor, see blocks.Elevation.wall.
LEDGE = .045    # Half of the sill board.
DEPTH = -.14    # Middle of the wall.
FITTED = {"Balconies": "LanternHouse", "Flats": "LanternHouse", "BlueHouse": "StairHouse", "Residence": "LanternHouse"}


@contextmanager
def recording(holes):
    """Note every opening with a sill that no shutter closes."""
    wall, walls = blocks.Elevation.wall, plaza.walls
    closed = []

    def note(self, mat, trim, base, openings):
        wall(self, mat, trim, base, openings)
        name = next(key for key, part in self.g.parts.items() if part is self.g.current)
        if not closed:
            holes.extend((name, self, x, width, base+sill+LEDGE, base+CROWN) for x, width, sill in openings if sill)

    def shut(*args, **settings):
        if settings.get("closed"):
            closed.append(True)
        try:
            return walls(*args, **settings)
        finally:
            closed.clear()

    blocks.Elevation.wall, plaza.walls = note, shut
    try:
        yield
    finally:
        blocks.Elevation.wall, plaza.walls = wall, walls


def find():
    """Middle, direction along the wall, width and height of each pane, in centimetres in the axes of the level."""
    holes = []
    with recording(holes):
        kit = district.build()
    panes = []
    for name, (x, y, z), yaw in kit.layout:
        template = FITTED.get(name, name)
        across, deep = 1, 1
        if template != name:
            across, deep = town.FOOTPRINTS[name][0]/12, town.FOOTPRINTS[name][1]/10
        a = radians(yaw)
        for part, wall, middle, width, low, high in holes:
            if part != template:
                continue
            u, v, _ = wall.point(middle, DEPTH, 0)
            u, v = u*across, v*deep
            i, j = wall.axis[0]*across, wall.axis[1]*deep
            long = width*hypot(i, j)
            i, j = i/hypot(i, j), j/hypot(i, j)
            # The importer mirrors X.
            panes.append((-100*(x+u*cos(a)-v*sin(a)), 100*(y+u*sin(a)+v*cos(a)), 100*(z+(low+high)/2),
                          -(i*cos(a)-j*sin(a)), i*sin(a)+j*cos(a), 100*long, 100*(high-low)))
    return panes


def text():
    rows = [f"\t{{{{{x:.1f}, {y:.1f}, {z:.1f}}}, {{{i:.4f}, {j:.4f}, 0.}}, {w:.1f}f, {h:.1f}f}},"
            for x, y, z, i, j, w, h in find()]
    return "\n".join(["// Written by ArtSource/Environments/Crash/panes.py. Do not edit.", *rows]) + "\n"


if __name__ == "__main__":
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(text(), encoding="utf-8", newline="\n")
    print(f"{len(find())} panes in {TARGET.name}")
