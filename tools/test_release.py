"""Regression cases for the release preparation, with an inert package."""

import os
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

    def test_relative_user_folder_is_cleaned(self):
        path = "../../../Users/someone/Epic Games/UE_5.9/Engine"
        self.add(release.SHIPPING, b"MZ" + path.encode("utf-16-le") + path.encode())
        release.prepare(self.source, self.root / "game", self.home)
        exe = (self.root / "game" / release.SHIPPING).read_bytes()
        self.assertEqual(len(exe), 2 + 3 * len(path))
        self.assertNotIn(b"someone", exe.replace(b"\0", b""))
        self.assertIn(b"/Epic Games/UE_5.9/Engine", exe)

    def test_leftover_user_folder_stops_the_release(self):
        self.add(release.SHIPPING)
        for number, text in enumerate((b"x/users/Someone", "C:\\Users\\someone\\x".encode("utf-16-le"), b"C:\\\\Users\\\\someone")):
            # Place the text across the border of two read blocks.
            self.add("CallOfProMod/Content/Paks/game.pak", b"\0" * ((16 << 20) - 9) + text)
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "user folder is left"):
                release.prepare(self.source, self.root / f"game{number}", self.home)

    def test_arm_pc_uses_the_bundled_x64_dotnet(self):
        dotnet = self.root / "Binaries/ThirdParty/DotNet/10.0/win-x64/dotnet.exe"
        dotnet.parent.mkdir(parents=True)
        dotnet.touch()
        for processor, expected in (("ARMv8 (64-bit) Family 8", str(dotnet.parent)), ("Intel64 Family 6", None)):
            with self.subTest(processor), patch.dict(os.environ, {"PROCESSOR_IDENTIFIER": processor, "PATH": "before"}):
                os.environ.pop("UE_DOTNET_DIR", None)
                with release.bundled_dotnet(self.root):
                    self.assertEqual(os.environ.get("UE_DOTNET_DIR"), expected)
                self.assertNotIn("UE_DOTNET_DIR", os.environ)
                self.assertEqual(os.environ["PATH"], "before")

    def test_development_build_is_refused(self):
        self.add("CallOfProMod/Binaries/Win64/CallOfProMod.exe")
        with self.assertRaisesRegex(ValueError, "Shipping"):
            release.prepare(self.source, self.root / "game", self.home)
        self.assertFalse((self.root / "game").exists())

    def test_plain_zip_joins_the_parts(self):
        self.add("CallOfProMod-Win64.zip.001", b"first")
        self.add("CallOfProMod-Win64.zip.002", b"second")
        self.add("CallOfProMod.json")
        release.plain_zip(self.source, self.root / "game.zip")
        self.assertEqual((self.root / "game.zip").read_bytes(), b"firstsecond")
        with patch.object(release, "ASSET_LIMIT", 11):
            release.plain_zip(self.source, self.root / "large.zip")
        self.assertFalse((self.root / "large.zip").exists())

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
