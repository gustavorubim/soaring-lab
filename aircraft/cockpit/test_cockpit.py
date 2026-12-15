"""Check the exported cockpit, including the baked visual position of each hand."""
import math
import os
from pathlib import Path
import struct
import unittest

OBJECTS = Path(__file__).resolve().parents[1] / "JS3" / "objects"
CATALOG = Path(os.environ.get("XPLANE_ROOT", "C:/X-Plane 12")) / "Resources/plugins/DataRefs.txt"


def interpolate(keys, value):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if a <= value <= b:
            return x + (value-a)/(b-a)*(y-x)
    raise AssertionError(f"missing keyframe for {value}")


class Cockpit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [s.split() for s in (OBJECTS/"cockpit.obj").read_text("ascii").splitlines() if s.strip()]

    def test_materials(self):
        names = {r[0]: r[1] for r in self.rows if r[0].startswith("TEXTURE")}
        self.assertEqual(set(names), {"TEXTURE", "TEXTURE_NORMAL", "TEXTURE_LIT"})
        for kind, name in names.items():
            with (OBJECTS/name).open("rb") as f:
                header = f.read(26)
                self.assertEqual(struct.unpack(">IIBB", header[16:]),
                                 (4096, 4096, 8, 6 if kind == "TEXTURE_NORMAL" else 2))

    def test_portrait_screen(self):
        root = OBJECTS.parent
        display = (root/"JS3_cockpit.obj").read_text("ascii").splitlines()
        self.assertIn("GLOBAL_cockpit_lit", display)
        self.assertEqual(display[display.index("ATTR_cockpit")+1], "TRIS 0 6")
        verts = [tuple(map(float,row.split()[1:])) for row in display if row.startswith("VT ")][:4]
        powered = (root/"JS3_RES_cockpit.obj").read_text("ascii").splitlines()
        self.assertEqual(verts,[tuple(map(float,row.split()[1:])) for row in powered if row.startswith("VT ")][:4])
        self.assertEqual([v[-2:] for v in verts], [(0,0),(1,0),(1,1),(0,1)])
        self.assertAlmostEqual(math.dist(verts[0][:3],verts[1][:3]),.120,places=6)
        self.assertAlmostEqual(math.dist(verts[1][:3],verts[2][:3]),.180,places=6)
        for i,expected in enumerate([0,.185,1.009]):
            self.assertAlmostEqual(sum(v[i] for v in verts)/4,expected,places=6)
        for file in ("JS3_cockpit_texture.png","cockpit_3d/-PANELS-/Panel.png",
                     "cockpit_3d/-PANELS-/Panel_General.png"):
            with (root/file).open("rb") as f:
                self.assertEqual(struct.unpack(">IIBB", f.read(26)[16:]), (1024,1024,8,2))

    def test_gauge_glass(self):
        rows = (OBJECTS/"cockpit_glass.obj").read_text("ascii").splitlines()
        for directive in ("BLEND_GLASS","NORMAL_METALNESS","GLOBAL_no_shadow"):
            self.assertIn(directive,rows)
        points = [tuple(map(float,s.split()[1:])) for s in rows if s.startswith("VT ")]
        indices = [int(v) for s in rows if s.startswith("IDX") for v in s.split()[1:]]
        self.assertEqual(len(points),4*241+16)
        self.assertEqual(len(indices),4*48*9*3+24)
        self.assertAlmostEqual(math.dist(points[-4][:3],points[-3][:3]),.120,places=6)
        self.assertAlmostEqual(math.dist(points[-3][:3],points[-2][:3]),.180,places=6)
        for i in range(0,len(indices),3):
            p,q,r=(points[j] for j in indices[i:i+3])
            self.assertLess((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]),0)
        for name in ("cockpit_glass.png","cockpit_glass_NML.png"):
            with (OBJECTS/name).open("rb") as f:
                self.assertEqual(struct.unpack(">IIBB", f.read(26)[16:]), (512,512,8,6))

    def test_auxiliary_lcd_clearance(self):
        # Check the cockpit hardware against each active rectangle in panel space.
        # The moving screen contents belong to the variant-specific root objects.
        c,s = math.cos(math.pi/10),math.sin(math.pi/10)
        apertures=[(-.179,-.055,.046,.032),(-.106,-.055,.048,.037),(.099,-.052,.051,.066)]
        for row in self.rows:
            if row[0]!="VT":
                continue
            x,y,z = map(float,row[1:4])
            d = (y-.185)*s + (z-1.009)*c + .009
            if not .00765 < d < .060:
                continue
            v = (y-.185)*c - (z-1.009)*s
            for cx,cy,w,h in apertures:
                self.assertFalse(abs(x-cx)<w/2 and abs(v-cy)<h/2, (x,v,d))
            self.assertGreaterEqual(math.hypot(x-.101,v-.024),.028)

    @unittest.skipUnless(CATALOG.is_file(), "local X-Plane dataref catalog unavailable")
    def test_animation_datarefs(self):
        refs = {s.split()[0] for s in CATALOG.read_text("utf-8", errors="replace").splitlines() if s.strip()}
        used = {r[-1].split("[")[0] for r in self.rows if r[-1].startswith("sim/")}
        self.assertFalse(used-refs)
        self.assertGreaterEqual(len(used), 14)

    def test_master_hardware(self):
        rotations=[list(map(float,r[1:8])) for r in self.rows
                   if r[0]=='ANIM_rotate' and r[-1]=='soaringlab/res/master_on']
        self.assertCountEqual(rotations,[[1,0,0,25,-25,0,1],[1,0,0,0,-102,0,1]])
        for file in ('JS3_RES_cockpit.obj','JS3_cockpit.obj'):
            panel=(OBJECTS.parent/file).read_text('ascii')
            self.assertEqual(panel.count('ATTR_manip_command hand soaringlab/res/master '),
                             int(file=='JS3_RES_cockpit.obj'))
            self.assertIn('ATTR_manip_command hand sim/systems/avionics_toggle ',panel)

    def test_clockwise_mesh(self):
        vertices,indices = [],[]
        cursor = depth = 0
        for op,*args in self.rows:
            if op=="VT":
                vertex = tuple(map(float,args))
                self.assertAlmostEqual(math.hypot(*vertex[3:6]), 1., places=5)
                self.assertTrue(all(0<=uv<=1 for uv in vertex[6:]))
                vertices.append(vertex)
            if op.startswith("IDX"):
                indices.extend(map(int,args))
            if op=="TRIS":
                self.assertEqual(int(args[0]),cursor)
                cursor += int(args[1])
            if op=="ANIM_begin":
                depth+=1
            if op=="ANIM_end":
                depth-=1
                self.assertGreaterEqual(depth,0)
        self.assertEqual(depth,0)
        self.assertLessEqual(len(vertices),65535)
        self.assertEqual(cursor,len(indices))
        for i in range(0,len(indices),3):
            a,b,c = (vertices[k] for k in indices[i:i+3])
            u,v,w = (b[j]-a[j] for j in range(3))
            x,y,z = (c[j]-a[j] for j in range(3))
            self.assertLess(sum(normal*(a[j]+b[j]+c[j]) for j,normal in
                                enumerate((v*z-w*y,w*x-u*z,u*y-v*x),3)),0)

    def test_calibration(self):
        # Input in simulator units, expected clockwise angle from twelve o'clock.
        cases = [
            ("airspeed_kts_pilot", [(0,-150), (110/1.852,-40), (270/1.852,120)]),
            ("altitude_ft_pilot", [(0,0), (1530/.3048,55.08), (5000/.3048,180)]),
            ("altitude_ft_pilot", [(0,0), (1530/.3048,190.8), (2100/.3048,36)]),
            ("barometer_setting_in_hg_pilot", [(1000/33.8638867,0), (1013/33.8638867,36.4)]),
        ]
        pts = [tuple(map(float,r[1:4])) for r in self.rows if r[0]=="VT"]
        indices = [int(a) for r in self.rows if r[0].startswith("IDX") for a in r[1:]]
        for i,r in enumerate(self.rows):
            if r[0]!="ANIM_rotate_begin" or "/radios/" in r[-1]:
                continue
            ref, checks = cases.pop(0)
            self.assertTrue(r[-1].endswith("/"+ref))
            origin = tuple(map(float,self.rows[i-1][1:4]))
            keys = []
            j = i+1
            while self.rows[j][0]=="ANIM_rotate_key":
                keys.append(tuple(map(float,self.rows[j][1:])))
                j+=1
            self.assertEqual(keys,sorted(keys))
            start = int(self.rows[j+2][1])
            tip = max((pts[k] for k in indices[start:start+9]),key=lambda p:math.dist(p,origin))
            x,y,z = (t-o for t,o in zip(tip,origin))
            pose = math.degrees(math.atan2(x,y*float(r[3])-z*float(r[2])))
            for value, expected in checks:
                degrees = pose-interpolate(keys,value)
                self.assertAlmostEqual(math.remainder(degrees-expected,360),0,places=3)
        self.assertFalse(cases)

    def test_live_com_and_transponder(self):
        frequencies = {"com1_frequency_hz_833":118025, "com1_standby_frequency_hz_833":124825,
                       "transponder_code":7501}
        read = {ref:[] for ref in frequencies}
        for i,r in enumerate(self.rows):
            if r[0]!="ANIM_rotate_begin" or "/radios/" not in r[-1]:
                continue
            name=r[-1].split("/")[-1]
            j=i+1
            keys=[]
            while self.rows[j][0]=="ANIM_rotate_key":
                keys.append(tuple(map(float,self.rows[j][1:])))
                j+=1
            self.assertEqual(self.rows[j+1][0],"ANIM_keyframe_loop")
            period=int(self.rows[j+1][1])
            read[name].insert(0,str(int(interpolate(keys,frequencies[name]%period)/36)))
        for name,digits in read.items():
            self.assertEqual("".join(digits),str(frequencies[name]))


if __name__=="__main__":
    unittest.main()
