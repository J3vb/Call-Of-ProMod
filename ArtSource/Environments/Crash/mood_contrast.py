"""Compare how well the soldier stands out in the pictures of CallOfProMod.Crash.Mood.

python mood_contrast.py <folder with the pictures>. Needs NumPy and Pillow.
"""
from pathlib import Path
import sys

import numpy as np
from PIL import Image


def load(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=float)


def main(folder):
    for first in sorted(folder.glob("*_0.png")):
        view = first.stem[:-2]
        if not (folder/f"{view}_0_soldier.png").exists():
            continue
        # The soldier covers the same pixels in every mood. Find them in the level's own light.
        mask = np.abs(load(folder/f"{view}_0_soldier.png")-load(first)).max(axis=2) > 14
        results = []
        mood = 0
        while (folder/f"{view}_{mood}_soldier.png").exists():
            change = np.abs(load(folder/f"{view}_{mood}_soldier.png")-load(folder/f"{view}_{mood}.png")).mean(axis=2)
            results.append(change[mask].mean() if mask.any() else 0.)
            mood += 1
        print(f"{view:9}{mask.sum():8} px  " + "  ".join(
            f"mood {i}: {value:5.1f} ({value/results[0]:.0%})" if results[0] else f"mood {i}: no soldier found"
            for i, value in enumerate(results)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
