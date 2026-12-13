import json
import subprocess
import sys
import unittest
from engine.replay import load, validate, ROOT


class Replay(unittest.TestCase):
    def test_rejects_bad_samples(self):
        for col, val in [(0, 77), (1, float("nan")), (5, -2)]:
            flight = load()
            flight["samples"][3][col] = val
            with self.assertRaises(ValueError):
                validate(flight["scenario"], flight)

    def test_eof_and_stop(self):
        for command in ("load\n", "load\nquit\nload\n"):
            reply = subprocess.check_output([sys.executable, "-I", ROOT / "replay.py"],
                                            input=command, text=True, timeout=4)
            self.assertEqual(json.loads(reply), load())
            self.assertEqual(len(load()["samples"]), 901)
