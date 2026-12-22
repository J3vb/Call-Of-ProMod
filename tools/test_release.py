"""Regression cases for the release preparation, with an inert package."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import release


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.source = self.root / "Windows"
        self.home = Path("C:/Users/someone")

    def add(self, name, data=b"data"):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def test_prepare_cleans_the_package(self):
        path = b"C:\\Users\\someone\\Epic Games\\Engine\\file.cpp"
        self.add(release.SHIPPING, b"MZ" + path + path.decode().encode("utf-16-le"))
        self.add("CallOfProMod/Content/Paks/game.pak")
        for name in ("CallOfProMod/Binaries/Win64/CallOfProMod-Win64-Shipping.pdb", "Manifest_NonUFSFiles_Win64.txt",
                     "Engine/Binaries/Win64/CrashReportClient.exe", "Engine/Extras/Redist/en-us/vc_redist.x64.exe"):
            self.add(name)
        release.prepare(self.source, self.root / "game", self.home)
        files = {p.relative_to(self.root / "game").as_posix() for p in (self.root / "game").rglob("*") if p.is_file()}
        self.assertEqual(files, {release.SHIPPING.as_posix(), "CallOfProMod/Content/Paks/game.pak", "GameVersion.txt", *release.NOTICES})
        exe = (self.root / "game" / release.SHIPPING).read_bytes()
        self.assertEqual(len(exe), (self.source / release.SHIPPING).stat().st_size)
        self.assertNotIn(b"someone", exe.replace(b"\0", b""))
        self.assertIn(b"file.cpp", exe)

    def test_development_build_is_refused(self):
        self.add("CallOfProMod/Binaries/Win64/CallOfProMod.exe")
        with self.assertRaisesRegex(ValueError, "Shipping"):
            release.prepare(self.source, self.root / "game", self.home)
        self.assertFalse((self.root / "game").exists())

    def test_launcher_needs_a_public_key(self):
        key = self.root / "key"
        for data in (b"", b"-----BEGIN ENCRYPTED PRIVATE KEY-----", release.P256):
            key.write_bytes(data)
            with patch.object(release, "run") as run, self.assertRaisesRegex(ValueError, "public P-256"):
                release.main(["launcher", "--public-key", str(key), "--out", str(self.root / "out")])
            run.assert_not_called()

    def test_output_stays_out_of_the_repository(self):
        with self.assertRaisesRegex(ValueError, "outside the repository"):
            release.main(["game", "--out", str(release.ROOT / "release")])


if __name__ == "__main__":
    unittest.main()
