"""Portable manifest and receipt checks. Header stubs never reach the editor."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import __main__ as cli
from .__main__ import inventory, verify
from .plan import EXPORT, MAPS, TARGET, plan, workspace


class EnvironmentImport(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.export = self.root / EXPORT
        self.export.mkdir(parents=True)
        rights = dict(author="Call Of ProMod environment team", origin="Original test fixture",
                      license="Internal project testing only", redistribution="local-only",
                      modifications="Generated", attribution="Call Of ProMod environment team")
        self.materials, self.meshes = [], []
        for key in ("Steel", "Amber"):
            mat = dict(name="M_EK_Test" + key, base_color=[0.1, 0.2, 0.3],
                       roughness=0.6, metallic=0.2, provenance=rights.copy())
            for field, suffix in zip(MAPS, ("BC", "N", "ORM"), strict=True):
                file = mat[field] = f"T_EK_Test{key}_{suffix}.png"
                (self.export / file).write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + file.encode())
            self.materials.append(mat)
        for name, size in (("SM_EK_TestVent", [120, 60, 100]), ("SM_EK_TestJib", [160, 60, 180])):
            (self.export / (name + ".fbx")).write_bytes(b"; FBX " + name.encode())
            self.meshes.append(dict(name=name, file=name + ".fbx", size_cm=size, nominal_size_cm=size,
                                    pivot="bottom_center", collision="box", provenance=rights.copy(),
                                    collision_boxes=[dict(center_cm=[0, 0, size[2] / 2], size_cm=size)],
                                    materials=[m["name"] for m in self.materials]))
        self.data = dict(version=1, units="cm", grid_cm=10, materials=self.materials, meshes=self.meshes)

    def review(self):
        (self.export / "manifest.json").write_text(json.dumps(self.data), encoding="utf-8")
        return plan(self.root)

    def reject(self, record, **changes):
        for key, value in changes.items():
            with self.subTest(key=key, value=value):
                previous = record[key]
                record[key] = value
                with self.assertRaises(ValueError):
                    self.review()
                record[key] = previous

    def test_shared_sources_and_stable_plan(self):
        self.materials[1]["normal_file"] = self.materials[0]["normal_file"]
        first = self.review()
        self.assertEqual([len(first[k]) for k in ("meshes", "materials", "textures")], [2, 2, 5])
        self.meshes.reverse()
        self.materials.reverse()
        self.assertEqual(self.review(), first)
        (self.export / self.meshes[0]["file"]).write_bytes(b"; FBX changed geometry")
        self.assertNotEqual(self.review()["plan_sha256"], first["plan_sha256"])

    def test_duplicate_sources_and_materials(self):
        first, second = self.meshes
        (self.export / second["file"]).write_bytes((self.export / first["file"]).read_bytes())
        with self.assertRaisesRegex(ValueError, "duplicate mesh"):
            self.review()
        self.meshes.pop()
        steel, amber = self.materials
        (self.export / amber["normal_file"]).write_bytes((self.export / steel["normal_file"]).read_bytes())
        with self.assertRaisesRegex(ValueError, "texture"):
            self.review()
        amber.update({k: steel[k] for k in MAPS})
        with self.assertRaisesRegex(ValueError, "duplicate material"):
            self.review()

    def test_names_slots_paths_and_rights(self):
        mesh, material = self.meshes[0], self.materials[0]
        self.reject(mesh, file="../SM_EK_TestVent.fbx", materials=mesh["materials"] * 2)
        self.reject(mesh, materials=["M_EK_Unknown"])
        self.reject(material, base_color_file="../T_EK_TestSteel_BC.png",
                    normal_file=material["orm_file"], metallic=True, roughness=1.1)
        for item in (mesh, material):
            self.reject(item["provenance"], author="Other", origin="Imported", license=" ",
                        redistribution="permitted", attribution="", modifications=None)
            self.reject(item["provenance"], origin="Not original", license="Unknown")
        for slot in ("..", "CON", "a/b", r"a\b"):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                workspace(slot, self.root)
        material["name"] = "M_EK_TESTAMBER"
        with self.assertRaisesRegex(ValueError, "duplicate name"):
            self.review()

    def test_geometry_contract(self):
        self.reject(self.data, units="m", grid_cm=1, version=True)
        mesh = self.meshes[0]
        self.reject(mesh, nominal_size_cm=[120, 61, 100], pivot="center",
                    collision="boxes", collision_boxes=[], size_cm=[120, 60, 0])
        self.reject(mesh["collision_boxes"][0], center_cm=[0, 0, 48], size_cm=[120, -60, 100])
        mesh.update(collision="boxes", collision_boxes=mesh["collision_boxes"] * 2)
        with self.assertRaisesRegex(ValueError, "duplicate collision"):
            self.review()

    def test_incomplete_or_edited_slot_stops_before_launch(self):
        reviewed = self.review()
        folder = self.root / "Content" / TARGET.removeprefix("/Game/")
        folder.mkdir(parents=True)
        (self.root / "Kit.uproject").write_text(json.dumps(cli.PROJECT), encoding="utf-8")
        asset = folder / "SM_EK_TestVent.uasset"
        asset.write_bytes(b"fixture")
        args = cli.argparse.Namespace(input=None, slot="Example")
        with patch.object(cli, "workspace", return_value=self.root), patch.object(cli.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "incomplete"):
                cli.apply(None, args, reviewed)
            (self.root / "packages.json").write_text(json.dumps(inventory(self.root)), encoding="utf-8")
            asset.write_bytes(b"edited")
            with self.assertRaisesRegex(ValueError, "edited"):
                cli.apply(None, args, reviewed)
            run.assert_not_called()

    def test_create_verify_and_reject_incomplete_evidence(self):
        reviewed = self.review()
        folder = self.root / "Content" / TARGET.removeprefix("/Game/")
        folder.mkdir(parents=True)
        for item in reviewed["meshes"] + reviewed["materials"] + reviewed["textures"]:
            (folder / (item["name"] + ".uasset")).write_bytes(item["name"].encode())
        files = inventory(self.root)
        metrics = {}
        for i, mesh in enumerate(self.meshes):
            x, y, z = mesh["size_cm"]
            metrics[mesh["name"]] = dict(minimum=[-x/2, -y/2, 0], maximum=[x/2, y/2, z],
                                         triangles=12, slots=mesh["materials"], boxes=1,
                                         blocked_at_center_cm=[48], geometry_sha256=str(i) * 64)
        receipt = dict(plan_sha256=reviewed["plan_sha256"], results=dict.fromkeys(files, "created"),
                       instances={m["name"]: 2 for m in self.meshes}, meshes=metrics)
        verify(reviewed, {}, files, receipt)
        receipt["results"] = dict.fromkeys(files, "verified")
        verify(reviewed, files, inventory(self.root), receipt)
        incomplete = dict.fromkeys(receipt["instances"], 1)
        for invalid in (dict(receipt, plan_sha256="wrong"), dict(receipt, results={}), dict(receipt, meshes={}),
                        dict(receipt, instances={}), dict(receipt, instances=incomplete)):
            with self.assertRaises(ValueError):
                verify(reviewed, files, files, invalid)
        key = self.meshes[0]["name"]
        for change in (dict(triangles=0), dict(slots=[]), dict(boxes=2), dict(geometry_sha256="1" * 64),
                       dict(minimum=[0, 0, 1])):
            wrong = {**metrics, key: dict(metrics[key], **change)}
            with self.assertRaises(ValueError):
                verify(reviewed, files, files, dict(receipt, meshes=wrong))
        with self.assertRaises(ValueError):
            verify(reviewed, files, dict(files, SM_EK_TestVent_1="extra"), receipt)
        (folder / "SM_EK_TestVent.uasset").write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "changed packages"):
            verify(reviewed, files, inventory(self.root), receipt)
        (folder / "Unexpected.umap").touch()
        with self.assertRaisesRegex(ValueError, "unexpected file"):
            inventory(self.root)
