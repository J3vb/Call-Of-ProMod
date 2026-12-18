"""Portable checks with generated source data. No editor or binary fixtures required."""

import copy
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import zlib

from . import __main__ as cli
from . import plan
from .ue_import import TAG, import_textures


def png(value):
    """Make a real one-pixel, 8-bit grayscale PNG."""
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes([0, value]))) + chunk(b"IEND", b""))


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.examples = plan.ROOT / "docs/asset-pipeline"
        self.manifest = self.root / "manifest.json"
        self.entries = json.loads((self.examples / "texture.json").read_text())["assets"]
        self.first = self.entries[0]
        self.target = self.first["target"]
        self.source = self.root / self.first["source"]
        self.source.parent.mkdir(parents=True)
        self.source.write_bytes(png(12))

    def review(self):
        self.manifest.write_text(json.dumps({"version": 1, "assets": self.entries}))
        return plan.plan(self.manifest, self.root)

    def second_texture(self):
        second = copy.deepcopy(self.first)
        second["source"] = "ArtSource/Materials/T_Block.png"
        second["target"] = "/Game/ProMod/Materials/T_Block"
        (self.root / second["source"]).write_bytes(png(45))
        self.entries.append(second)
        return second

    def test_real_cli_dry_run_and_rejected_approval(self):
        # Use a disposable checkout layout so this test never writes to the artists' folders.
        shutil.copytree(Path(__file__).parent, self.root / "tools/asset_pipeline",
                        ignore=shutil.ignore_patterns("__pycache__"))
        expected = self.review()
        command = [sys.executable, "-B", "-m", "tools.asset_pipeline", "manifest.json"]
        before = set(self.root.rglob("*"))
        run = subprocess.run(command, cwd=self.root, capture_output=True, check=True)
        self.assertEqual(json.loads(run.stdout), expected)
        self.assertEqual(set(self.root.rglob("*")), before)
        self.assertEqual(expected["assets"][0]["sha256"], hashlib.sha256(png(12)).hexdigest())
        failed = subprocess.run([*command, "--apply", "wrong"], cwd=self.root, capture_output=True)
        self.assertNotEqual(failed.returncode, 0)
        self.assertIn(b"incorrect approval", failed.stderr)

    def test_delivery_example_and_dependencies(self):
        self.entries = json.loads((self.examples / "delivery.json").read_text())["assets"]
        for entry in self.entries:
            path = self.root / entry["source"]
            path.parent.mkdir(parents=True, exist_ok=True)
            header = b"glTF\x02\x00\x00\x00" if path.suffix == ".glb" else b"; FBX "
            path.write_bytes(header + path.stem.encode())
        reviewed = self.review()
        targets = [a["target"] for a in reviewed["assets"]]
        self.assertLess(targets.index(self.entries[3]["target"]), targets.index(self.entries[2]["target"]))
        self.entries.reverse()
        self.assertEqual(self.review(), reviewed)
        with self.assertRaisesRegex(ValueError, "review-only"):
            plan.approved_plan(self.manifest, reviewed["plan_sha256"], self.root)

    def test_missing_and_lfs_sources_together(self):
        self.second_texture()
        self.source.unlink()
        (self.root / self.entries[1]["source"]).write_bytes(
            b"version https://git-lfs.github.com/spec/v1\noid sha256:" + b"a" * 64 + b"\nsize 100\n")
        with self.assertRaisesRegex(ValueError, r"(?s)missing source.*missing Git LFS data"):
            self.review()

    def test_unsafe_inputs(self):
        for key, invalid in {
            "source": ["ArtSource/Props/../T.png", "C:/T.png", "ArtSource/Props/a\\b.png",
                       "ArtSource/Props/NUL.png", "/ArtSource/Props/T.png", "ArtSource/Props/T.png:bad",
                       "ArtSource/Levels/T.png"],
            "target": ["/Game/ProModX/T", "/Game/ProMod/../T", "/Game/ProMod/T.T", "/Game/ProMod//T"],
            "scale": [True, 0, 2, -1, float("nan"), float("inf")],
            "type": ["material", "static_mesh", []],
            "references": [None, ["missing"], ["/Game/ProMod/Unknown"], [self.target]],
            "provenance": [{}, dict(self.first["provenance"], license=" "),
                           dict(self.first["provenance"], redistribution="restricted")],
        }.items():
            for value in invalid:
                with self.subTest(key=key, value=value), patch.dict(self.first, {key: value}):
                    with self.assertRaises(ValueError):
                        self.review()

    def test_reject_aliases(self):
        other = self.root / "other.png"
        self.source.rename(other)
        try:
            self.source.symlink_to(other)
        except OSError as exc:
            self.skipTest(f"symlink unavailable: {exc}")
        with self.assertRaisesRegex(ValueError, "unsafe link"):
            self.review()

    def test_duplicate_keys_and_invalid_version(self):
        for data in ['{"version":1,"version":1}', '{"version":true,"assets":[{}]}']:
            self.manifest.write_text(data)
            with self.assertRaises(ValueError):
                plan.plan(self.manifest, self.root)

    def test_invalid_texture_or_potential_tile(self):
        self.source.write_bytes(b"plain text")
        with self.assertRaisesRegex(ValueError, "invalid PNG"):
            self.review()
        self.first["source"] = "ArtSource/Materials/T_Wall_1001.png"
        self.first["target"] = "/Game/ProMod/T_Wall_1001"
        (self.root / self.first["source"]).write_bytes(png(12))
        self.assertEqual(self.review()["assets"][0]["action"], "review-only")

    def test_duplicates(self):
        other = self.second_texture()
        for key in ("source", "target"):
            value = self.target.upper().replace("/GAME/PROMOD/", "/Game/ProMod/") if key == "target" else self.first[key]
            with patch.dict(other, {key: value}), self.assertRaisesRegex(ValueError, f"duplicate {key}"):
                self.review()
        (self.root / other["source"]).write_bytes(png(12))
        with self.assertRaisesRegex(ValueError, "duplicate sha256"):
            self.review()

    def test_inconsistent_target_folder_case_before_first_import(self):
        other = self.second_texture()
        other["target"] = "/Game/ProMod/materials/Other/T_Block"
        with self.assertRaisesRegex(ValueError, "target folder case"):
            self.review()
        other["target"] = "/Game/ProMod/Materials/Other/T_Block"
        self.assertEqual(len(self.review()["assets"]), 2)

    def test_approval_pins_provenance_and_source(self):
        approval = self.review()["plan_sha256"]
        self.first["provenance"]["origin"] = "Different origin"
        self.review()
        with self.assertRaisesRegex(ValueError, "plan changed"):
            plan.approved_plan(self.manifest, approval, self.root)
        approval = self.review()["plan_sha256"]
        self.source.write_bytes(png(41))
        with self.assertRaisesRegex(ValueError, "plan changed"):
            plan.approved_plan(self.manifest, approval, self.root)

    def editor(self):
        class Texture:
            def get_path_name(inner):
                return self.target + ".T_Lockyard_Sign"

        ue = Mock()
        ue.Texture2D = Texture
        ue.AssetImportTask.return_value.get_objects.return_value = [Texture()]
        system = ue.get_editor_subsystem.return_value
        system.does_asset_exist.return_value = False
        return ue, system

    def test_create_once_then_verify_without_writes(self):
        ue, system = self.editor()
        reviewed = self.review()
        self.assertEqual(import_textures(ue, reviewed, self.root), {self.target: "created"})
        task = ue.AssetImportTask.return_value
        for key in ("replace_existing", "save"):
            task.set_editor_property.assert_any_call(key, False)
        texture = task.get_objects.return_value[0]
        stamp = plan.digest(reviewed["assets"][0])
        system.set_metadata_tag.assert_called_once_with(texture, TAG, stamp)
        system.does_asset_exist.return_value = True
        system.load_asset.return_value = texture
        system.get_metadata_tag.return_value = stamp
        self.assertEqual(import_textures(ue, reviewed, self.root), {self.target: "verified"})
        ue.AssetToolsHelpers.get_asset_tools.return_value.import_asset_tasks.assert_called_once_with([task])
        system.save_loaded_asset.assert_called_once_with(texture, False)

    def test_reject_redirected_texture_even_with_matching_stamp(self):
        reviewed = self.review()
        ue, system = self.editor()
        system.does_asset_exist.return_value = True
        texture = ue.Texture2D()
        texture.get_path_name = lambda: "/Game/ProMod/Moved/T_Lockyard_Sign.T_Lockyard_Sign"
        system.load_asset.return_value = texture
        system.get_metadata_tag.return_value = plan.digest(reviewed["assets"][0])
        with self.assertRaisesRegex(ValueError, "refusing to replace"):
            import_textures(ue, reviewed, self.root)
        ue.AssetImportTask.assert_not_called()
        system.save_loaded_asset.assert_not_called()

    def test_later_conflict_stops_entire_batch(self):
        self.second_texture()
        ue, system = self.editor()
        system.does_asset_exist.side_effect = [False, True]
        system.load_asset.return_value = ue.Texture2D()
        system.get_metadata_tag.return_value = "other"
        with self.assertRaisesRegex(ValueError, "refusing to replace"):
            import_textures(ue, self.review(), self.root)
        ue.AssetImportTask.assert_not_called()
        system.save_loaded_asset.assert_not_called()

    def test_new_package_appears_before_save(self):
        ue, system = self.editor()
        reviewed = self.review()
        task = ue.AssetImportTask.return_value
        with patch("pathlib.Path.exists", return_value=False) as exists:
            # Simulate a conflict after import, before the explicit package save.
            task.get_objects.side_effect = lambda: self.conflict(ue, exists)
            with self.assertRaisesRegex(ValueError, "package conflict"):
                import_textures(ue, reviewed, self.root)
        system.save_loaded_asset.assert_not_called()

    @staticmethod
    def conflict(ue, exists):
        exists.return_value = True
        return [ue.Texture2D()]

    def test_unexpected_outputs_or_save_failure(self):
        ue, system = self.editor()
        task = ue.AssetImportTask.return_value
        for objects in [[], [ue.Texture2D(), ue.Texture2D()], [object()]]:
            task.get_objects.return_value = objects
            with self.assertRaisesRegex(ValueError, "unexpected import output"):
                import_textures(ue, self.review(), self.root)
        system.save_loaded_asset.assert_not_called()
        task.get_objects.return_value = [ue.Texture2D()]
        system.save_loaded_asset.return_value = False
        with self.assertRaisesRegex(ValueError, "save failed"):
            import_textures(ue, self.review(), self.root)

    @patch.object(subprocess, "run")
    def test_commandlet_requires_complete_fresh_receipt(self, run):
        reviewed = self.review()
        with self.assertRaisesRegex(ValueError, "no import receipt"):
            cli.run_editor("editor", self.manifest, reviewed)

        def finish(*args, **kwargs):
            receipt = Path(kwargs["env"]["PROMOD_RECEIPT"])
            self.assertFalse(receipt.exists())
            receipt.write_text(json.dumps(report))

        run.side_effect = finish
        report = {"plan_sha256": reviewed["plan_sha256"], "results": {}}
        with self.assertRaisesRegex(ValueError, "incomplete"):
            cli.run_editor("editor", self.manifest, reviewed)
        report["results"][self.target] = "verified"
        self.assertEqual(cli.run_editor("editor", self.manifest, reviewed), report)
