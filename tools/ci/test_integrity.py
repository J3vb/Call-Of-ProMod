"""Focused regressions for Git LFS content and the multiplayer build identity."""

import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import check


class IntegrityTests(unittest.TestCase):
    def test_exact_pointer_and_payload(self):
        with tempfile.TemporaryDirectory() as output:
            path = Path(output) / "preview.png"
            path.write_bytes(b"abc")
            pointer = (b"version https://git-lfs.github.com/spec/v1\noid sha256:" +
                       hashlib.sha256(b"abc").hexdigest().encode() + b"\nsize 3\n")

            def verify(blob, hydrated=False):
                size = str(len(blob)).encode()
                batch = b"f" * 40 + b" blob " + size + b"\n" + blob + b"\n"
                with patch.object(check, "git", side_effect=[b"name\0filter\0lfs\0", size, batch]):
                    check.check_assets([str(path)], hydrated)

            verify(pointer, True)
            for blob in (pointer + b"\n", pointer + b"\nextra", pointer.replace(b"size 3", b"size 0")):
                with self.subTest(blob=blob), self.assertRaisesRegex(ValueError, "pointer"):
                    verify(blob)
            for corrupt in (b"bad", pointer):
                path.write_bytes(corrupt)
                with self.assertRaisesRegex(ValueError, "payload"):
                    verify(pointer, True)

    def test_required_maps_and_art(self):
        paths = set(check.git("ls-files", "-z").decode().split("\0"))
        check.check_playable_assets(paths)
        for missing in ("Content/ProMod/Maps/Wawa/Lvl_Wawa.umap", "Resources/FrontEnd/Crash.png",
                        "Content/ProMod/Weapons/Field/Impacts/M_FieldImpacts.uasset",
                        "Content/ProMod/Weapons/Field/Impacts/T_FieldImpacts.uasset",
                        "Content/ProMod/Weapons/Field/Blast/M_FieldBlast.uasset",
                        "Content/ProMod/Weapons/Field/Flashbang/M_FieldFlashbang.uasset",
                        "Content/ProMod/Weapons/Field/Smoke/M_FieldSmoke.uasset",
                        "Content/ProMod/Weapons/Field/Flash/M_FieldFlash.uasset",
                        "Content/ProMod/Weapons/Field/Debris/M_FieldDust.uasset",
                        "Content/ProMod/Weapons/Field/Debris/M_FieldChip.uasset",
                        "Content/ProMod/Weapons/Field/Breaking/M_FieldPane.uasset",
                        "Content/ProMod/Weapons/Field/Fire/M_WreckFlame.uasset"):
            with self.assertRaisesRegex(ValueError, missing):
                check.check_playable_assets(paths - {"CallOfProMod/" + missing})

    def test_game_version(self):
        for value in (b"0.1.0.1", b"9999.9999.9999.999999999"):
            for ending in (b"", b"\n", b"\r\n"):
                self.assertEqual(check.game_version(value + ending), value.decode())
        for invalid in (b"v0.1.0.1", b"00.1.0.1", b"0.1.0.01", b"0.1.0.0", b"0.1.0", b"0.1.0.1 ",
                        b"10000.1.0.1", b"0.1.0.1000000000", b"0.1.0.1\n\n", b"\xef\xbb\xbf0.1.0.1"):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "GameVersion"):
                check.game_version(invalid)
