"""Analytical and recorded polar checks with the bundled JS3 glide log."""

import json
from pathlib import Path
import unittest
from xml.etree import ElementTree

from hashlib import sha256
from polar import Estimate, FIRST_GLIDE, REF, read_glide, reference, svg


HERE = Path(__file__).resolve().parent
LOG = HERE.parents[1] / "docs/js3-glide.json"


class Polars(unittest.TestCase):
    def test_fit_anchors_and_interpolation_bounds(self):
        for model, (_, points) in REF.items():
            for v, sink in points:
                self.assertAlmostEqual(reference(model, v), sink)
            self.assertIsNone(reference(model, points[0][0] - .1))
            self.assertIsNone(reference(model, points[-1][0] + .1))

    def test_live_reference_capture(self):
        result = read_glide(json.loads(LOG.read_bytes()))
        self.assertEqual(result["model"], "JS3")
        self.assertGreaterEqual(result["duration_s"], 30)
        if sha256(LOG.read_bytes()).hexdigest() == FIRST_GLIDE:
            self.assertAlmostEqual(result["mass_kg"], 398, places=2)
            self.assertAlmostEqual(result["duration_s"], 56.33, places=2)
            self.assertAlmostEqual(result["measured_te_mps"], .6233, places=4)
            self.assertAlmostEqual(result["equivalent_sink_mps"], .5627, places=4)
            self.assertAlmostEqual(result["residual_pct"], -1, places=1)

    def test_screen_discontinuities_and_ineligible_flights(self):
        for field in ("paused", "tow", "replay", "overridden", "airbrakes", "gear"):
            data = json.loads(LOG.read_bytes())
            for r in data["samples"][::10]:
                r[field] = 1
            with self.assertRaises(ValueError, msg=field):
                read_glide(data)
        data = json.loads(LOG.read_bytes())
        data["samples"][0]["aircraft"] = "JS3_RES.acf"
        with self.assertRaises(ValueError):
            read_glide(data)

    def test_ask21_fixed_gear_and_mass_normalization(self):
        # Synthetic constant-glide fixture, no Laminar assets required.
        data = {"status": "complete", "samples": [
            dict(aircraft="ASK21.acf", paused=0, tow=0, overridden=0, on_ground=0,
                 replay=0, gear=1, airbrakes=0, wind_vertical_mps=0, agl_m=700,
                 ias_kt=101.9*1.05/1.852, tas_mps=101.9*1.05/3.6,
                 time_s=i, roll_deg=0, mass_kg=468*1.05**2, msl_m=800-.9*1.05*i)
            for i in range(45)]}
        row = read_glide(data)
        self.assertAlmostEqual(row["equivalent_kmh"], 101.9)
        self.assertAlmostEqual(row["residual_mps"], 0)

    def test_exported_model_curve_and_figure(self):
        estimate = Estimate(HERE.parent / "JS3/JS3.acf", HERE, "JS3")
        for kph, target in REF["JS3"][1]:
            self.assertAlmostEqual(estimate.sink(kph), target, delta=.1*target)
        chart = ElementTree.fromstring(svg({"JS3": estimate}, []))
        self.assertEqual(len(chart.findall("{*}polyline")), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
