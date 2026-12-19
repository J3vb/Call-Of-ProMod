"""Synthetic fixtures. CI needs neither Blender nor hydrated scene files."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

from .__main__ import scene_file
from .atlas import diagram, project, require_png
from .survey import first_box, survey, world_boxes


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.spec = dict(name="Fixture", plan=dict(center=[1, 0], pixels=[1440, 960], ppm=40, grid=5),
                         edge=[[-5, -5], [5, -5], [5, 5], [-5, 5]], source="Fixture.blend",
                         probes=[["Sight", [0, 0, 1], [6, 0, 1]]], use="Local", notes={},
                         view_pixels=[1280, 720])
        self.placement = dict(
            layout=[["Block", [3, 0, 0], 90]], starts=[[0, 0, 90]], materials={},
            cameras=[["View", [0, 0, 1], 0, 0, 80], ["Plan", [0, 0, 90], 90, -90, 90]],
            assets={"Block": dict(group="Cover", slots=[], boxes=[[[0, 0, 1], [1, 2, 2], 0]])})

    def test_transform_offset_and_local_yaw(self):
        assets = {"B": {"boxes": [((1, 2, 3), (2, 4, 6), 15)]}}
        box, = world_boxes([("B", (5, 6, 7), 90)], assets)
        self.assertEqual(box, (0, 3, 7, 10, 1, 2, 3, 105))

    def test_finite_segment_and_first_hit(self):
        boxes = [(1, 5, 0, 1, 1, 1, 1, 0), (2, 2, 0, 1, .5, 1, 1, 90)]
        self.assertIsNone(first_box(boxes, (0, 0, 1), (.9, 0, 1)))
        self.assertIsNone(first_box(boxes, (0, 0, 2.1), (10, 0, 2.1)))
        self.assertEqual(first_box(boxes, (0, 0, 1), (10, 0, 1)), (.1, 2))
        self.assertEqual(first_box(boxes, (2, 0, 1), (10, 0, 1)), (0., 2))
        self.assertEqual(first_box(boxes, (5, 0, 3), (5, 0, -1)), (.25, 1))

    def test_scale_and_height(self):
        data = survey(self.spec, self.placement)
        self.assertEqual(data["plan"]["extent"], [10, 10])
        self.assertEqual(project(data["plan"], 1, 0), (720, 480))
        self.assertEqual(project(data["plan"], 2, 1), (760, 440))
        self.assertEqual(len(data["cameras"]), 1)
        self.assertAlmostEqual(data["rays"][0]["box"]["distance"], 2)
        root = ElementTree.fromstring(diagram(data))
        self.assertEqual(root.attrib["viewBox"], "0 0 1440 960")
        self.assertIn("2.00", list(root.itertext()))

    def test_provenance(self):
        data = survey(self.spec, self.placement)
        self.assertEqual(data["assets"]["Block"]["source"], "Fixture.blend#SM_Block")
        self.placement["assets"]["Block"].update(use="Restricted", source="Test drawing")
        data = survey(self.spec, self.placement)
        self.assertEqual(data["assets"]["Block"]["use"], "Restricted")
        self.assertEqual(data["assets"]["Block"]["source"], "Test drawing")

    def test_bad_frame_and_output_paths(self):
        for config in (dict(name="../existing"), dict(view_pixels=[0, 0]),
                       dict(edge=[[1, 1], [2, 2], [30, 0]]), dict(probes=[])):
            with self.subTest(config=config), self.assertRaises(ValueError):
                survey(self.spec | config, self.placement)
        for key in ("../escape", "overhead", "View"):
            self.placement["cameras"][1][0] = key
            with self.subTest(camera=key), self.assertRaises(ValueError):
                survey(self.spec, self.placement)

    def test_lfs_stays_local(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            scene = root / "Scene.blend"
            blob = b"fixture"
            oid = hashlib.sha256(blob).hexdigest()
            scene.write_text(f"version https://git-lfs.github.com/spec/v1\noid sha256:{oid}\nsize 7\n")
            pointer = scene.read_bytes()
            cache = root / oid[:2] / oid[2:4]
            cache.mkdir(parents=True)
            with patch("subprocess.check_output", return_value=f"LocalMediaDir={root}\n"):
                with self.assertRaises(ValueError):
                    scene_file(scene, root / "missing")
                for payload in (blob, b"changed"):
                    (cache / oid).write_bytes(payload)
                    with tempfile.TemporaryDirectory(dir=root) as scratch:
                        if payload == blob:
                            path, digest = scene_file(scene, Path(scratch))
                            self.assertEqual((path.read_bytes(), digest), (blob, oid))
                        else:
                            with self.assertRaises(ValueError):
                                scene_file(scene, Path(scratch))
            self.assertEqual(scene.read_bytes(), pointer)
            with self.assertRaises(ValueError):
                require_png(scene, [1280, 720])
