"""Compare how well the soldier stands out in the pictures of CallOfProMod.Crash.Mood.

python mood_contrast.py <folder with the pictures>. Needs NumPy and Pillow.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image


def load(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=float)


def soldier_box(changed):
    """Rows and columns of the largest group of changed pixels. Gaps of a few pixels do not split it."""
    near = changed.copy()
    for down in range(-2, 3):
        for right in range(-2, 3):
            near |= np.roll(changed, (down, right), (0, 1))
    left = set(zip(*(axis.tolist() for axis in np.nonzero(near))))
    best = []
    while left:
        group = [left.pop()]
        for row, column in group:
            for step in ((row+1, column), (row-1, column), (row, column+1), (row, column-1)):
                if step in left:
                    left.remove(step)
                    group.append(step)
        if len(group) > len(best):
            best = group
    if not best:
        return slice(0), slice(0)
    rows, columns = zip(*best)
    return slice(min(rows), max(rows)+1), slice(min(columns), max(columns)+1)


def main(folder):
    for first in sorted(folder.glob("*_0.png")):
        view = first.stem[:-2]
        changes = []
        while (folder/f"{view}_{len(changes)}_soldier.png").exists():
            mood = f"{view}_{len(changes)}"
            changes.append(np.abs(load(folder/f"{mood}_soldier.png")-load(folder/f"{mood}.png")))
        if not changes:
            continue
        # Leaves and fire move between two pictures, but only the soldier changes the same place in every mood.
        seen = [change.max(axis=2) > 14 for change in changes]
        box = soldier_box(np.logical_and.reduce(seen))
        mask = np.logical_or.reduce(seen)[box]
        results = [change.mean(axis=2)[box][mask].mean() if mask.any() else 0. for change in changes]
        place = f"x {box[1].start}-{box[1].stop} y {box[0].start}-{box[0].stop}"
        print(f"{view:9}{mask.sum():6} px  {place:22}" + "  ".join(
            f"mood {i}: {value:5.1f} ({value/results[0]:.0%})" if results[0] else f"mood {i}: no soldier found"
            for i, value in enumerate(results)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
