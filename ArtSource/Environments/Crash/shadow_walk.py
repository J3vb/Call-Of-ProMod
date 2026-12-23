"""Find places that get darker or lighter while walking towards them, from CallOfProMod.Crash.Shadows.

python shadow_walk.py <folder with walk.csv> [place]. Needs NumPy. With a place it lists what changes most there.
A change is the difference in brightness (0 to 255) between two stretches of 1.6 m, less what the whole picture does.
"""
import csv
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np

SPAN = 4
SAMPLE = .4


def load(path):
    walks = defaultdict(list)
    with open(path, newline="", encoding="utf-8-sig") as file:
        for place, variant, x, y, z, up, *light in csv.reader(file):
            walks[place, variant].append(((float(x), float(y), float(z), float(up)),
                                          [float(value) if value else np.nan for value in light]))
    return {key: (np.array([row[0] for row in rows]), np.array([row[1] for row in rows])) for key, rows in walks.items()}


def steps(light):
    """Change at every sample for every place: the mean of the next SPAN samples less the mean of the last SPAN."""
    if light.shape[1] < 2*SPAN:
        return np.full((len(light), 1), np.nan)
    drift = np.zeros(light.shape[1])
    pairs = np.diff(light, axis=1)
    known = np.isfinite(pairs).any(axis=0)
    drift[1:][known] = np.nanmedian(pairs[:, known], axis=0)
    light = light-np.cumsum(drift)
    windows = np.lib.stride_tricks.sliding_window_view(light, SPAN, axis=1).mean(axis=2)
    return windows[:, SPAN:]-windows[:, :-SPAN]


def main(folder, only=None):
    walks = load(folder/"walk.csv")
    print("Share of places that change by more than 12 while walking, and the 99th percentile of the change")
    for place in dict.fromkeys(key[0] for key in walks):
        for variant in (key[1] for key in walks if key[0] == place):
            points, light = walks[place, variant]
            change = steps(light)
            seen = np.isfinite(change).any(axis=1)
            if not seen.any():
                print(f"{place:8} {variant:16} too short")
                continue
            largest = np.nanmax(np.abs(change[seen]), axis=1)
            print(f"{place:8} {variant:16}{(largest > 12).mean():6.1%}{np.percentile(largest, 99):7.1f}  of {seen.sum()}")
            if place != only:
                continue
            for index in np.flatnonzero(seen)[np.argsort(-largest)[:12]]:
                at = int(np.nanargmax(np.abs(change[index])))
                x, y, z, up = points[index]
                print(f"    {change[index, at]:+6.1f} after {(at+SPAN)*SAMPLE:4.1f} m at ({x:.0f}, {y:.0f}, {z:.0f}) "
                      f"{'ground' if up > .7 else 'wall'}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else None)
