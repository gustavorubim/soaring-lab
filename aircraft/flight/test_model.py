"""Read the exported package as a consumer. Does not import the generator."""

from math import cos, isfinite, pi, radians, sin, tan
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1] / "JS3"
M = .3048
KG = .45359237


def read_model(name):
    raw = (ROOT / name).read_text("ascii")
    if not raw.startswith("I\n1200 Version\nACF\n\nPROPERTIES_BEGIN\n"):
        raise ValueError("Incorrect ACF header")
    fields = {}
    for line in raw.split("PROPERTIES_BEGIN\n", 1)[1].split("PROPERTIES_END\n", 1)[0].splitlines():
        tag, key, value = line.split(" ", 2)
        if tag != "P" or key in fields:
            raise ValueError(f"Malformed or duplicate property {key}")
        fields[key] = value
    if not raw.endswith("PANEL_2D_END\nPANEL_3D_BEGIN\nPANEL_3D_END\n"):
        raise ValueError("Unclosed panel section")
    return fields


class FlightModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = read_model("JS3.acf")

    def n(self, key):
        value = float(self.p[key])
        self.assertTrue(isfinite(value), key)
        return value

    def wing(self, i, field):
        return self.n(f"_wing/{i}/_{field}")

    def projected_span(self, i):
        length = self.wing(i, "semilen_SEG") * M
        sweep = radians(self.wing(i, "sweep_design"))
        dihedral = radians(self.wing(i, "dihed_design"))
        return length * cos(sweep) * cos(dihedral)

    def area(self, i):
        count = int(self.wing(i, "els"))
        chord = [self.wing(i, f"chord_for_RIB/{j}") * M for j in range(count + 1)]
        return self.projected_span(i) * (sum(chord) - .5 * (chord[0] + chord[-1])) / count

    def test_planform_and_connected_quarter_chords(self):
        self.assertAlmostEqual(sum(self.projected_span(i) for i in range(8)), 18, places=5)
        self.assertAlmostEqual(sum(self.area(i) for i in range(8)), 9.95, delta=.003)
        fin_aft = (self.wing(10, "part_z") + .75 * self.wing(10, "Croot")) * M
        self.assertAlmostEqual(fin_aft, 6.86, places=5)
        for i in range(6):
            with self.subTest(wing=i):
                length = self.wing(i, "semilen_SEG")
                swept = radians(self.wing(i, "sweep_design"))
                dihedral = radians(self.wing(i, "dihed_design"))
                offsets = [self.wing(i, "is_right_mult") * self.projected_span(i) / M,
                           length * cos(swept) * sin(dihedral), length * sin(swept)]
                for axis, distance in zip("xyz", offsets):
                    actual = self.wing(i + 2, "part_" + axis)
                    self.assertAlmostEqual(self.wing(i, "part_" + axis) + distance, actual, places=5)
                self.assertAlmostEqual(self.wing(i, "Ctip"), self.wing(i + 2, "Croot"))
        for i in range(0, 10, 2):
            self.assertEqual(self.wing(i, "is_right_mult"), -1)
            self.assertEqual(self.wing(i + 1, "is_right_mult"), 1)
            self.assertAlmostEqual(self.area(i), self.area(i + 1))

    def test_unpowered_electrical_system(self):
        # X-Plane defaults to an engine-driven generator if this key is absent.
        for field in ("num_engn", "num_prop", "num_generators", "num_inverters"):
            self.assertEqual(self.n("acf/_" + field), 0)
        self.assertEqual(self.n("acf/_num_batteries"), 1)
        self.assertGreater(self.n("acf/_battery_watt_hr_max"), 0)
        self.assertEqual(self.p["acf/_tailnum"], "N318SL")

    def test_structure_and_flight_controls(self):
        for i in range(11):
            elements = int(self.wing(i, "els"))
            self.assertLessEqual(elements, 10)
            self.assertEqual(self.wing(i, "s_dim"), 2 * elements)
            self.assertEqual(self.wing(i, "part_specs_eq"), 1)
            self.assertEqual(self.wing(i, "part_specs_invis"), 1)
            for field, active in (("flap1", range(4)), ("sbrk1", range(2)),
                                  ("ailn1", (4, 5)), ("elev1", (8, 9)), ("rudd1", (10,))):
                bits = [self.wing(i, f"{field}/{n}") for n in range(10)]
                self.assertEqual(any(bits[:elements]), i in active, f"{i}/{field}")
                self.assertFalse(any(bits[elements:]))
            for row in range(20):
                for col in range(18):
                    for axis in range(3):
                        self.n(f"_wing/{i}/_geo_xyz/{row},{col},{axis}")
        stops = [self.n(f"acf/_flap1_dn/{i}") for i in range(int(self.n("acf/_flap_detents")) + 1)]
        self.assertEqual(len(stops), 6)
        self.assertEqual(stops, sorted(set(stops)))
        self.assertLess(stops[0], 0)
        self.assertGreater(stops[-1], 0)
        self.assertIn(0, stops)

    def test_tow_mass_balance_and_gear(self):
        for key in ("is_glider", "user_can_fly", "has_get_tow", "has_get_tow_new"):
            self.assertEqual(self.n("acf/_" + key), 1)
        self.assertEqual(self.n("acf/_num_engn"), 0)
        self.assertLess(self.n("acf/_get_tow_new/2"), self.n("acf/_get_tow/2"))
        self.assertAlmostEqual(self.n("acf/_m_max") * KG, 600)
        self.assertAlmostEqual(self.n("acf/_m_empty") * KG + 80, 398)
        self.assertEqual(self.n("acf/_m_jett"), 0)
        self.assertAlmostEqual(self.n("acf/_fixed_max/1") * KG, 79)
        self.assertEqual(self.n("acf/_fixed_ref/1,2"), self.n("acf/_cgZ"))
        self.assertEqual(self.n("acf/_fixed_ref/2,2"), self.n("acf/_cgZ"))
        self.assertEqual(self.n("acf/_fixed_ref/1,0"), -self.n("acf/_fixed_ref/2,0"))
        self.assertEqual(self.n("acf/_fixed_max/1"), self.n("acf/_fixed_max/2"))
        self.assertLess((self.n("acf/_m_empty") + 2 * self.n("acf/_fixed_max/1")
                         + self.n("acf/_fixed_max/0")) * KG, 600)
        cg = self.n("acf/_cgZ") * M
        self.assertLess(self.n("acf/_cgZ_fwd") * M, cg)
        self.assertLess(cg, self.n("acf/_cgZ_aft") * M)
        z = [self.n(f"_gear/{i}/_gear_z") * M for i in (0, 1)]
        y = [(self.n(f"_gear/{i}/_gear_y") - self.n(f"_gear/{i}/_leg_len")
              - self.n(f"_gear/{i}/_tire_radius")) * M for i in (0, 1)]
        self.assertLess(z[0], cg)
        self.assertGreater(z[1], cg)
        self.assertEqual(self.n("_gear/0/_gear_can_retract"), 1)
        self.assertEqual(self.n("_gear/1/_gear_can_retract"), 0)
        rest_slope = (y[1] - y[0]) / (z[1] - z[0])
        self.assertAlmostEqual(rest_slope, tan(radians(self.n("acf/_the_eqlbm"))), delta=.01)

    def test_eye_clearance_and_model_attachments(self):
        eye_y, eye_z = (self.n(f"acf/_pe_xyz/{axis}") * M for axis in (1, 2))
        profiles = [(self.n(f"_body/0/_geo_xyz/{i},0,2") * M,
                     self.n(f"_body/0/_geo_xyz/{i},0,1") * M) for i in range(20)]
        self.assertEqual(profiles, sorted(profiles))
        above = min(roof for z, roof in profiles if abs(z - eye_z) < .32)
        self.assertGreater(above - eye_y, .08)
        self.assertEqual(self.n("_obja/count"), 5)
        self.assertEqual(self.p["_obja/3/_v10_att_file_stl"], "cockpit_glass.obj")
        self.assertAlmostEqual(self.wing(0, "part_y") * M, .408)
        self.assertAlmostEqual(self.wing(8, "part_y") * M, 1.42)
        for i in range(5):
            name = self.p[f"_obja/{i}/_v10_att_file_stl"]
            self.assertEqual(name, "../JS3_cockpit.obj" if i==0 else Path(name).name)
            target = (ROOT / "objects" / name).resolve()
            self.assertTrue(target.is_relative_to(ROOT))
            lines = target.read_text("utf-8").splitlines()
            self.assertEqual(lines[:3], ["I", "800", "OBJ"])
            for line in lines:
                if line.startswith(("TEXTURE ", "TEXTURE_NORMAL ", "TEXTURE_LIT ")):
                    asset = target.parent / line.split(None, 1)[1]
                    self.assertTrue(asset.is_file(), str(asset))
                match = re.search(r"sim/flightmodel2/wing/(aileron1|flap1|elevator1|rudder1)_deg\[(\d+)\]", line)
                if match:
                    surface, index = match.groups()
                    group = {"aileron1": "ailn1", "flap1": "flap1",
                             "elevator1": "elev1", "rudder1": "rudd1"}[surface]
                    self.assertTrue(any(self.wing(index, f"{group}/{n}") for n in range(10)), line)

    def load_polar(self, i):
        names = {self.p[f"_wing/{i}/_afl_file_{n}"] for n in (1, 2, 3)}
        self.assertEqual(len(names), 1)
        path = ROOT / "Airfoils" / names.pop()
        lines = path.read_text("ascii").splitlines()
        self.assertEqual(lines[:3], ["I", "1110 Version", "1234 device type code"])
        self.assertEqual(lines[19], "1")
        self.assertEqual(len(lines[20].split()), 25)
        self.assertEqual(lines[21], "alpha cl cd cm:")
        table = [tuple(map(float, row.split())) for row in lines[22:]]
        grid = list(range(-180, -20)) + [i/10 for i in range(-200, 201)] + list(range(21, 181))
        self.assertEqual([row[0] for row in table], grid)
        for angle, cl, cd, cm in table:
            self.assertTrue(0 < cd < 2 and abs(cl) < 2 and abs(cm) < 1)
        return table

    def test_res_variant_mass_balance_and_attachments(self):
        res = read_model("JS3_RES.acf")
        self.assertEqual(self.p["acf/_num_engn"], "0")
        self.assertNotIn("_engn/0/_type", self.p)
        self.assertNotIn("res.obj", self.p.values())
        for key, value in self.p.items():
            if key.startswith(("_body/", "_wing/", "_gear/", "acf/_cg", "acf/_get_tow")):
                self.assertEqual(res[key], value, key)
        self.assertAlmostEqual(float(res["acf/_m_max"]) * KG, 575)
        self.assertAlmostEqual(float(res["acf/_m_empty"]) * KG + 80, 480)
        self.assertAlmostEqual(float(res["acf/_fixed_max/1"]) * KG, 27.5)
        self.assertEqual(res["acf/_fixed_ref/1,2"], res["acf/_cgZ"])
        full = sum(float(res[key]) for key in ("acf/_m_empty", "acf/_fixed_max/0", "acf/_fixed_max/1", "acf/_fixed_max/2"))
        self.assertLessEqual(full * KG, 575.001)
        self.assertAlmostEqual(float(res["acf/_Vne_kts"]) * 1.852, 270)
        self.assertAlmostEqual(float(res["acf/_Va_kts"]) * 1.852, 195)
        names = [res[f"_obja/{i}/_v10_att_file_stl"] for i in range(int(res["_obja/count"]))]
        self.assertEqual(names, ["../JS3_RES_cockpit.obj", "exterior.obj", "cockpit.obj",
                                 "res.obj", "cockpit_glass.obj", "exterior_glass.obj"])
        for name in names:
            path = (ROOT / "objects" / name).resolve()
            self.assertTrue(path.is_relative_to(ROOT) and path.is_file(), str(path))
        mast = (ROOT / "objects/res.obj").read_text(encoding="utf-8")
        for ref in ("soaringlab/res/deployment", "soaringlab/res/angle"):
            self.assertIn(ref, mast)
        for line in mast.splitlines():
            if line.startswith(("TEXTURE ", "TEXTURE_NORMAL ", "TEXTURE_LIT ")):
                self.assertTrue((ROOT / "objects" / line.split()[1]).is_file())

    def test_res_drive_and_propeller(self):
        res = read_model("JS3_RES.acf")
        for key in ("_num_engn", "_num_prop", "_num_xmsn", "_num_batteries", "_num_buses"):
            self.assertEqual(res[f"acf/{key}"], "1")
        self.assertEqual(res["_engn/0/_type"], "ELE")
        self.assertEqual(res["acf/_xmsn_of_prop/0"], res["acf/_xmsn_of_engn/0"])
        power = float(res["_engn/0/_power_max_limit"]) * 745.699872
        self.assertAlmostEqual(power, 40000, places=3)
        available = float(res["acf/_nom_bat_volt"]) * float(res["acf/_max_bat_amp"])
        self.assertGreater(available * float(res["acf/_elec_drive_eta"]), power)
        self.assertAlmostEqual(float(res["acf/_battery_watt_hr_max"]), 7400)
        self.assertEqual(res["_prop/0/_num_blades"], "2")
        self.assertEqual(res["_blad/0/_part_specs_invis"], "1")
        self.assertEqual(res["acf/_folding_prop_EQ"], "1")
        self.assertAlmostEqual(float(res["_blad/0/_semilen_SEG"]) * M, .60)
        self.assertEqual(float(res["_engn/0/_RSC_redline_ENGN"]), 4350)
        for axis, expected in zip("xyz", (0, 1.30, 2.75)):
            for group in ("_blad", "_engn"):
                self.assertAlmostEqual(float(res[f"{group}/0/_part_{axis}"]) * M, expected)
        angles = [float(res[f"_blad/0/_incidence/{i}"]) for i in range(10)]
        self.assertTrue(all(0 < b < a < 90 for a, b in zip(angles, angles[1:])))
        for n in (1, 2, 3):
            self.assertTrue((ROOT / "Airfoils" / res[f"_blad/0/_afl_file_{n}"]).is_file())

    def test_airfoils_and_analytical_sink(self):
        # This is a design regression only. It deliberately excludes X-Plane,
        # dynamic trim and ground effects. A matching estimate is not a flight log.
        foils = [self.load_polar(i) for i in range(11)]
        area = sum(self.area(i) for i in range(8))
        span = sum(self.projected_span(i) for i in range(8))
        frontal = 0
        for i in range(20):
            w = self.n(f"_body/0/_geo_xyz/{i},4,0") * M
            h = (self.n(f"_body/0/_geo_xyz/{i},0,1") - self.n(f"_body/0/_geo_xyz/{i},8,1")) * M / 2
            frontal = max(frontal, pi * w * h)
        fin = self.wing(10, "semilen_SEG") * M * cos(radians(self.wing(10, "sweep_design")))
        fin *= (self.wing(10, "Croot") + self.wing(10, "Ctip")) * M / 2
        tail = self.area(8) + self.area(9) + fin
        parasite = (self.n("_body/0/_part_cd") * frontal + foils[8][360][2] * tail) / area
        attached = [row for row in foils[0] if -2 <= row[0] <= 10]
        for kph, target in ((100, .55), (130, .72), (160, 1.12)):
            speed = kph / 3.6
            cl = 398 * 9.80665 / (.5 * 1.225 * speed**2 * area)
            induced = cl**2 / (pi * (span**2 / area) * .94)
            profile = min(attached, key=lambda row: abs(cl - row[1]))[2]
            sink = speed * (parasite + induced + profile) / cl
            print(f"Analytical estimate only: {kph} km/h, sink {sink:.3f} m/s, reference {target:.2f}")
            self.assertAlmostEqual(sink, target, delta=target * .1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
