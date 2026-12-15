import base64
import csv
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from zipfile import ZipFile
from engine.xcsoar import (REFS, LIFT_REFS, configure, coordinate, sentence, stream,
                           practice_location, thermal_cup, aircraft_key)


class Devices(unittest.TestCase):
    def test_aircraft_profile_and_map(self):
        ask = base64.b64encode(b"Laminar Research/Schleicher ASK 21/ASK21.acf\0")
        self.assertEqual(aircraft_key(ask, 1), "ASK21")
        self.assertIsNone(aircraft_key(ask, 0))
        other = aircraft_key(base64.b64encode(b"Other.acf"), 1)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root/"maps").mkdir()
            for mapname in ("ALPS.xcm", "AUS_ADELAIDE.xcm"):
                (root/"maps"/mapname).touch()
            profile = configure(root, 1234, aircraft="ASK21", region="AUS_ADELAIDE.xcm")
            self.assertIn('PolarName="ASK-21"',profile.read_text())
            self.assertIn("AUS_ADELAIDE.xcm",profile.read_text())
            configure(root, 4567, aircraft="JS3", region="ALPS.xcm")
            self.assertIn('PolarName="JS-3 (18m)"',profile.read_text())
            self.assertNotIn("ASK-21",profile.read_text())
            self.assertIn("ALPS.xcm",profile.read_text())
            separate=configure(root,1234,aircraft=other)
            self.assertNotEqual(separate,profile)
            self.assertNotIn("PolarName",separate.read_text())

    def test_location_and_checksum(self):
        self.assertEqual(coordinate(-34.6, 2),"3436.00000")
        self.assertEqual(coordinate(7.37, 3),"00722.20000")
        self.assertEqual(coordinate(12.9999999999, 2),"1300.00000")
        self.assertEqual(sentence("GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,," )[-5:],"*47\r\n")

    def test_frame(self):
        sample = dict(day=0, utc=60, msl=2100, lat=-34.6, lon=138.8, ground=25,
                      track=-10, tas=30, pressure=7000, te=-120)
        data = stream(sample).decode().splitlines()
        self.assertIn("3436.00000,S,13848.00000,E",data[0])
        self.assertIn("48.60,350.00",data[1])
        self.assertIn("108.00,2133.6,-0.61",data[2])

    def test_profile_isolation(self):
        with tempfile.TemporaryDirectory() as td:
            profile = configure(Path(td),5678)
            profile.write_text(profile.read_text() + 'UserPreference="yes"\n')
            configure(Path(td),6789)
            result=profile.read_text()
            self.assertIn('UserPreference="yes"',result)
            self.assertEqual(result.count("PortTCPPort="),1)
            self.assertIn('PortTCPPort="6789"',result)
            self.assertIn('PortIPAddress="127.0.0.1"',result)
            self.assertIn('SkyLinesTrackingEnabled="0"',result)
            self.assertNotIn('DisclaimerAcknowledgedVersion',result)
            self.assertIn('LastSeenNewsVersion="7.46.1"',result)


class ThermalOverlay(unittest.TestCase):
    def test_cup_hotspot(self):
        header, row = csv.reader(thermal_cup(-34.6, 7.37).decode().splitlines())
        self.assertEqual(len(header), 11)
        self.assertEqual(len(row), len(header))
        self.assertEqual(row[0], "SIM Thermal")
        self.assertEqual(row[3:7], ["3436.000S", "00722.200E", "", "1"])
        self.assertTrue(row[10].startswith("Hotspot"))
        self.assertIn(b"1300.000N,12300.000W", thermal_cup(12.9999999999, -123))

    def test_snapshot_read_only_and_visibility(self):
        names = [REFS["acf"], *LIFT_REFS.values()]
        refs = [dict(name=name, id=i) for i, name in enumerate(names)]
        acf = base64.b64encode(b"Aircraft\\JS3\\JS3_RES.acf\0").decode()
        with patch("engine.xcsoar.http.client.HTTPConnection") as connect:
            conn = connect.return_value
            response = conn.getresponse.return_value
            response.status = 200

            def read(*values):
                response.read.side_effect = [json.dumps({"data": v}) for v in (refs, *values)]
                return practice_location()

            self.assertEqual(read(acf, 1, 1, 45, -7, 1, 1), (45, -7))
            connect.assert_called_once_with("127.0.0.1", 8086, timeout=.45)
            self.assertIsNone(read(acf, 0))
            self.assertIsNone(read(acf, 1, 0))
            self.assertIsNone(read(acf, 1, 1, 45, -7, 0))
            self.assertIsNone(read(acf, 1, 1, 91, -7))
            self.assertIsNone(read(acf, 1, 1, 45, float("nan")))
            self.assertIsNone(read(base64.b64encode(b"other.acf").decode()))
            conn.request.side_effect = ConnectionRefusedError
            self.assertIsNone(practice_location())
            for call in conn.request.call_args_list:
                self.assertEqual(call.args[0], "GET")
                self.assertTrue(call.args[1].startswith("/api/v3/datarefs"))

    def test_existing_waypoints_and_hide_on_restart(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td)
            profile = configure(data, 1234)
            existing = r"%LOCAL_PATH%\waypoints\my.cup"
            profile.write_text(profile.read_text() + f'WPFileList="{existing}"\n')
            user_file = data / "waypoints" / "user.cup"
            user_file.parent.mkdir()
            user_file.write_bytes(b"pilot's waypoints")
            with tempfile.TemporaryDirectory(prefix="sl-lift-", dir=data) as folder:
                directory = Path(folder)
                configure(data, 1234, directory, (45, -7))
                cup = directory / "thermal.cup"
                self.assertEqual(cup.read_bytes(), thermal_cup(45, -7))
                generated = rf"%LOCAL_PATH%\{directory.name}\thermal.cup"
                self.assertIn(f'WPFileList="{existing}|{generated}"', profile.read_text())
            self.assertFalse(cup.exists())
            configure(data, 1234)
            self.assertIn(f'WPFileList="{existing}"', profile.read_text())
            self.assertNotIn("sl-lift-", profile.read_text())
            self.assertEqual(user_file.read_bytes(), b"pilot's waypoints")

    def test_retain_map_airfields_and_ignore_bad_archive(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td)
            archive = data / "maps" / "ALPS.xcm"
            archive.parent.mkdir()
            with ZipFile(archive, "w") as z:
                z.writestr("waypoints.cup", b"embedded")
                z.writestr("../unrelated", b"ignore")
            with tempfile.TemporaryDirectory(prefix="sl-lift-", dir=data) as folder:
                directory = Path(folder)
                profile = configure(data, 1234, directory, (0, 0))
                self.assertEqual((directory / "waypoints.cup").read_bytes(), b"embedded")
                self.assertIn("waypoints.cup|", profile.read_text())
                self.assertIn("thermal.cup", profile.read_text())
                self.assertFalse((data / "unrelated").exists())
            archive.write_bytes(b"invalid archive")
            with tempfile.TemporaryDirectory(prefix="sl-lift-", dir=data) as folder:
                configure(data, 4321, Path(folder), (0, 0))
                self.assertNotIn("sl-lift-", profile.read_text())
                self.assertIn('PortTCPPort="4321"', profile.read_text())
