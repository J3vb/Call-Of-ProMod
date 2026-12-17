"""Offline regression checks for the Lockyard authoring geometry."""

from itertools import product
import json
from math import sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from . import analysis
from .__main__ import export


class LockyardRoutes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as tmp:
            cls.scene = export("village", Path(tmp))
            cls.report = json.loads((Path(tmp) / "report.json").read_text(encoding="utf-8"))
            cls.plan = (Path(tmp) / "plan.svg").read_text(encoding="utf-8")
        cls.solids = [(p["name"], analysis.bounds(p)) for p in cls.scene["parts"] if p["collision"]]

    def test_starts_and_routes(self):
        starts = self.scene["starts"]
        self.assertEqual(len(starts), 10)
        self.assertEqual(self.report["spawn_rays"], 25 * (3 * 3) ** 2)
        for start in starts:
            for target in ("A", "B", "Mid"):
                route = self.report["paths"][f"{start['name']}-{target}"]
                self.assertEqual(list(route[0][:2]), start["position"][:2])
                self.assertEqual(list(route[-1]), self.scene["points"][target])

    def test_plan_is_current(self):
        svg = Path(__file__).resolve().parents[3] / "docs/maps/lockyard/plan.svg"
        self.assertEqual(self.plan, svg.read_text(encoding="utf-8"))

    def test_timing_budgets(self):
        for speed in ("walk_s", "sprint_s"):
            self.assertTrue(5 <= self.report["contact"][speed]
                            <= self.report["contact_with_10cm_margin"][speed] <= 9)
        times = self.report["timings"]
        self.assertTrue(8 <= times["A-B"]["walk_s"] <= 14)
        # Allow a short setup lead on defence. Compare the fastest legal slots.
        for target in ("A", "B", "Mid"):
            first = [min(times[f"{side}{i}-{target}"]["sprint_s"] for i in range(1, 6))
                     for side in ("Attack", "Defense")]
            self.assertLessEqual(abs(first[0] - first[1]), 2.5, target)

    def test_sites_cannot_watch_each_other(self):
        def views(site):
            x, y, z = self.scene["points"][site]
            offsets = [(0, 0), *product((-155, 155), repeat=2)]
            return [(x + dx, y + dy, z + analysis.EYES[0]) for dx, dy in offsets]

        for a, b in product(views("A"), views("B")):
            self.assertTrue(any(analysis.intersects(box, a, b) for _, box in self.solids), (a, b))

    def test_alternate_entries_and_interiors(self):
        # Remove the bridge and both outside stair flights. The third flight
        # and inland approach must still connect all ten starts to both sites.
        removed = {"Bridge", "BarrelSteps", "HoistSteps"}
        self.assertTrue(removed.issubset(name for name, _ in self.solids))
        floor = analysis.ground([box for name, box in self.solids if name not in removed])
        links = analysis.graph(floor)
        origin = tuple(self.scene["points"]["Mid"][:2])
        distance, _ = analysis.distances(links, [origin])
        for p in [s["position"] for s in self.scene["starts"]] + list(self.scene["points"].values()):
            self.assertTrue(tuple(p[:2]) in distance, p)

        # Constrain the search to each building so a detour around its walls
        # cannot pass for a usable through-room. Graph edges are bidirectional.
        for room in ("Customs", "Office"):
            walls = [box for name, box in self.solids if name == room]
            left, right = min(w[0] for w in walls), max(w[3] for w in walls)
            north, south = min(w[1] for w in walls) - 75, max(w[4] for w in walls) + 75
            inside = {p: z for p, z in floor.items()
                      if left < p[0] < right and north <= p[1] <= south}
            entry = [p for p in inside if p[1] < north + analysis.GRID and p in distance]
            reached, _ = analysis.distances(analysis.graph(inside), entry)
            self.assertTrue(any(y > south - analysis.GRID for x, y in reached), room)

    def test_skip_clearance(self):
        # Ideal ballistic envelope only. Allow the full capsule diameter on
        # top of the obstacle's thin axis for a run-up perpendicular to it.
        for name in ("WestSkip", "EastSkip"):
            x0, y0, _, x1, y1, height = next(b for n, b in self.solids if n == name)
            self.assertGreater(height, analysis.STEP)
            time_above = 2 * sqrt(405 ** 2 - 2 * 980 * height) / 980
            self.assertGreater(analysis.SPRINT * time_above,
                               min(x1 - x0, y1 - y0) + 2 * analysis.RADIUS, name)

    def test_bad_starts_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "Invalid spawn floor"):
            analysis.analyze({**self.scene, "parts": []})
        with self.assertRaisesRegex(ValueError, "Overlapping starts"):
            analysis.check_starts([], [[(0, 0)], [(30, 0)]])
        with self.assertRaisesRegex(ValueError, "Exposed opening"):
            # A narrow pillar blocks a centred eye but permits a full lean.
            analysis.check_starts([(-10, -20, 0, 10, 20, 240)], [[(-200, 0)], [(200, 0)]])
