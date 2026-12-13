import csv
from pathlib import Path
import tempfile
import unittest
from engine.region import records, region
from engine.xcsoar import launch_waypoints


class RegionTest(unittest.TestCase):
    def test_offline_and_changed_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.assertIsNone(region("YPAD", folder=folder))
            original = folder / "AUS_ADELAIDE.xcm"
            original.write_bytes(b"custom")
            with self.assertRaises(ValueError):
                region("YPAD", True, folder)
            self.assertEqual(original.read_bytes(), b"custom")

    def test_incomplete_shape(self):
        with self.assertRaises(ValueError):
            list(records(bytes(107) + b"\x18"))

    def test_field_cup(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            launch_waypoints(folder, [], {}, folder, [(-34.5+i*.01, 138.8) for i in range(7)])
            rows = list(csv.reader((folder / 'thermal.cup').read_text().splitlines()))
            self.assertEqual(len(rows), 8)
            self.assertEqual(rows[-1][0], "SIM Thermal 7")
            self.assertEqual(len({row[1] for row in rows[1:]}), 7)
