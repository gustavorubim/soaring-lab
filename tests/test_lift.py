"""Validate the recorded JS3 training runs, not a substitute for live flights."""
import json
import math
import unittest
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def height(row):
    return row["msl_m"] + row["tas_mps"] ** 2 / (2 * 9.80665)


class PracticeLift(unittest.TestCase):
    def pass_data(self, name, active):
        log = json.loads((DOCS / ("lift-" + name + ".json")).read_bytes())
        rows, cell = log["samples"], log["cell"]
        self.assertEqual(log["mode"], 1 + active)
        self.assertAlmostEqual(rows[-1]["time_s"] - rows[0]["time_s"], 42, delta=.4)
        radii = []
        for row in rows:
            self.assertTrue(row["aircraft"].endswith("/JS3.acf"))
            self.assertFalse(row["paused"] or row["on_ground"] or row["gear"] or row["airbrakes"])
            self.assertEqual(row["assisted"], active)
            self.assertAlmostEqual(row["mass_kg"], 398, delta=.01)
            self.assertLess(abs(row["roll_deg"]), 1)
            self.assertEqual(row["flap_deg"], 0)
            self.assertEqual(row["wind_vertical_mps"], 0)
            north = (row["latitude_deg"] - cell["lat"]) * 111320
            east = (row["longitude_deg"] - cell["lon"]) * 111320 * math.cos(math.radians(cell["lat"]))
            radii.append(math.hypot(east, north))
        self.assertLess(min(radii), 10)
        self.assertGreater(min(radii[0], radii[-1]), 300)
        expected = 0
        for a, b, radius in zip(rows, rows[1:], radii):
            dt = b["time_s"] - a["time_s"]
            self.assertTrue(0 < dt < .5)
            if radius < 300:
                expected += 2 * math.exp(-.5 * (radius / 100) ** 2) * dt
        return height(rows[-1]) - height(rows[0]), expected

    def test_markers_against_assisted(self):
        for suffix in ("", "-repeat"):
            with self.subTest(run=suffix):
                baseline, _ = self.pass_data("markers" + suffix, 0)
                assisted, expected = self.pass_data("assisted" + suffix, 1)
                self.assertAlmostEqual(assisted - baseline, expected, delta=.6)
