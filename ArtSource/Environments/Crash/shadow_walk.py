"""Compare the same shadow from 40 m to 3 m in the pictures of CallOfProMod.Crash.Shadows.

python shadow_walk.py <folder with the pictures>. Needs NumPy and Pillow.
Writes one sheet per place: a row per setting, the camera comes closer from left to right, the last column is the
shadow as it should be. Prints how much darker the shade is than the light, and how well it follows the real shadow.
"""
import csv
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

SIZE = 160


def perspective(corners):
    """Coefficients for Image.transform, from a square of SIZE pixels to the four corners in the picture."""
    rows, values = [], []
    for (x, y), (u, v) in zip(((0, 0), (SIZE, 0), (SIZE, SIZE), (0, SIZE)), corners):
        rows += [[x, y, 1, 0, 0, 0, -u*x, -u*y], [0, 0, 0, x, y, 1, -v*x, -v*y]]
        values += [u, v]
    return np.linalg.solve(np.array(rows, float), np.array(values, float))


def measure(ground, shade):
    light = np.asarray(ground.convert("L"), float)
    lit, dark = light[~shade].mean(), light[shade].mean()
    return 1-dark/max(lit, 1.), -np.corrcoef(light.ravel(), shade.ravel().astype(float))[0, 1]


def main(folder):
    spots = {}
    with open(folder/"pictures.csv", newline="", encoding="utf-8-sig") as file:
        for name, *numbers in csv.reader(file):
            spot, variant, metres = Path(name).stem.split("_")
            points = np.array(numbers, float).reshape(4, 2)
            spots.setdefault(spot, {}).setdefault(variant, []).append((int(metres), folder/name, points))
    for spot, variants in spots.items():
        rows = (folder/f"{spot}_truth.txt").read_text(encoding="utf-8-sig").split()
        mask = np.array([[cell == "1" for cell in row] for row in rows])
        truth = Image.fromarray(np.where(mask, 60, 210).astype(np.uint8)).resize((SIZE, SIZE), Image.Resampling.NEAREST)
        shade = np.asarray(truth) < 128
        columns = max(map(len, variants.values()))
        sheet = Image.new("RGB", (110+(columns+1)*(SIZE+4), 20+len(variants)*(SIZE+4)), "white")
        draw = ImageDraw.Draw(sheet)
        print(f"{spot}: darker / follows the real shadow")
        for row, (variant, pictures) in enumerate(variants.items()):
            top = 20+row*(SIZE+4)
            draw.text((4, top+SIZE//2), variant, fill="black")
            text = []
            for column, (metres, path, points) in enumerate(pictures):
                with Image.open(path) as picture:
                    ground = picture.convert("RGB").transform((SIZE, SIZE), Image.Transform.PERSPECTIVE,
                                                              perspective(points), Image.Resampling.BICUBIC)
                left = 110+column*(SIZE+4)
                sheet.paste(ground, (left, top))
                if row == 0:
                    draw.text((left, 4), f"{metres} m", fill="black")
                darker, follows = measure(ground, shade)
                text.append(f"{metres:2} m {darker:4.0%}/{follows:4.2f}")
            sheet.paste(truth, (110+columns*(SIZE+4), top))
            print(f"  {variant:12}" + "  ".join(text))
        sheet.save(folder/f"walk_{spot}.png")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
