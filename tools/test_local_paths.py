from pathlib import Path, PureWindowsPath
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import local_paths


class LocalPathTests(unittest.TestCase):
    def test_paths_are_replaced_at_the_same_length(self):
        home = PureWindowsPath("C:/Users/someone")
        for folder in ("D:/Work/Call Of ProMod", "D:/Work/Call Of ProMod2"):
            root = PureWindowsPath(folder)
            tail = "/ArtSource/Weapons/LOD/SKM_Test_LOD1.fbx"
            paths = [folder + tail, (folder + tail).replace("/", "\\"), (folder + tail).lower(),
                     (folder + tail).replace("/", "\\\\")]
            data = b"\0\1".join([path.encode() for path in paths] + [paths[0].encode("utf-16-le")])
            with tempfile.TemporaryDirectory() as place:
                file = Path(place) / "SKM_Test.uasset"
                file.write_bytes(data)
                self.assertEqual(local_paths.scan(file, root, home), (5, 5))
                self.assertEqual(file.read_bytes(), data)
                self.assertEqual(local_paths.scan(file, root, home, fix=True), (5, 0))
                clean = file.read_bytes()
                self.assertEqual(len(clean), len(data))
                self.assertNotIn(b"work", clean.lower())
                self.assertNotIn("work".encode("utf-16-le"), clean.lower())
                self.assertEqual(clean.count(b"SKM_Test_LOD1.fbx"), 3)
                self.assertEqual(local_paths.scan(file, root, home), (0, 0))

    def test_other_home_paths_are_reported_but_kept(self):
        data = b"C:\\Users\\Someone\\Desktop\\x.fbx ../../ArtSource/y.fbx"
        with tempfile.TemporaryDirectory() as place:
            file = Path(place) / "SM_Test.uasset"
            file.write_bytes(data)
            root, home = PureWindowsPath("D:/Work"), PureWindowsPath("C:/Users/someone")
            self.assertEqual(local_paths.scan(file, root, home, fix=True), (1, 1))
            self.assertEqual(file.read_bytes(), data)


if __name__ == "__main__":
    unittest.main()
