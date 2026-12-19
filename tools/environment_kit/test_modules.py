"""Lightweight module checks also run in CI without Blender or hydrated LFS files."""
import unittest

from . import modules


def blocked(part, x, z):
    """Trace through the local Y axis at a given lateral offset and height."""
    for box in part.boxes:
        cx, _, cz = box["center_cm"]
        w, _, h = box["size_cm"]
        if abs(cx-x) < w/2 and abs(cz-z) < h/2:
            return True
    return False


class FoundryTests(unittest.TestCase):
    def setUp(self):
        parts = modules.parts()
        self.parts = {p.key: p for p in parts}
        self.assertEqual(len(parts), len(self.parts))

    def test_grid(self):
        self.assertEqual(set(self.parts), set(modules.NOMINAL))
        for key, part in self.parts.items():
            w, d, h = modules.NOMINAL[key]
            self.assertTrue(all(n > 0 and n % 10 == 0 for n in (w, d, h)))
            self.assertTrue(part.solids and part.boxes)
            for box in part.boxes:
                self.assertTrue(all(n > 0 for n in box["size_cm"]))
                x, _, z = box["center_cm"]
                width, _, height = box["size_cm"]
                self.assertLessEqual(abs(x) + width/2, w/2)
                self.assertGreaterEqual(z - height/2, 0)
                self.assertLessEqual(z + height/2, h)
        for key in ("Wall", "Door", "Window"):
            self.assertEqual(modules.NOMINAL[key], (240, 30, 320))

    def test_passage(self):
        door = self.parts["Door"]
        for x in (-69, 0, 69):
            for z in range(1, 230):
                self.assertFalse(blocked(door, x, z))
        for x, z in ((-71, 96), (71, 96), (0, 231)):
            self.assertTrue(blocked(door, x, z))

    def test_cover(self):
        for key in ("Wall", "Fence"):
            self.assertTrue(all(blocked(self.parts[key], 0, z) for z in (48, 104, 164)))
        window = self.parts["Window"]
        for z in (48, 89, 207):
            self.assertTrue(blocked(window, 0, z))
        for z in (91, 104, 164, 205):
            self.assertFalse(blocked(window, 0, z))
            self.assertTrue(blocked(window, 71, z))
