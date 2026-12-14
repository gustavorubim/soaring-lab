"""Compile the Soaring Lab 18 m prototype to X-Plane 12 text assets.

All dimensions in the design model are metres from the nose, x right, y up,
z aft. Plane Maker serializes dimensions in feet and masses in pounds.
No local aircraft template, aircraft files or simulator installation needed.
"""

from argparse import ArgumentParser
from dataclasses import dataclass, replace
from itertools import product
from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt
from pathlib import Path


OUTPUT = Path(__file__).resolve().parents[1] / "JS3"
FT = 1 / 0.3048
LB = 1 / 0.45359237
CG = 2.38
PILOT = (0, 0.38, 1.54)
GLIDE_OBJECTS = (("../JS3_cockpit.obj", 6149), ("exterior.obj", 24),
                 ("cockpit.obj", 24), ("exterior_glass.obj", 8198))
OBJECTS = (*GLIDE_OBJECTS[:-1], ("cockpit_glass.obj", 8199), GLIDE_OBJECTS[-1])
FLAPS = (-4, -2, 0, 4, 8, 16)


def mix(a, b, weight):
    return a + (b - a) * weight


@dataclass(frozen=True)
class Foil:
    name: str
    thickness: float
    camber: float
    lift_zero: float
    drag_floor: float
    pitch: float

    def section(self):
        # Chord coordinates relative to c/4. Preserve two trailing edge
        # vertices for the upper and lower surfaces used by Airfoil Maker.
        samples = (0, 0.027, 0.10, 0.28, 0.47, 0.73, 1)
        points = []
        for side in (1, -1):
            for x in samples if side == 1 else reversed(samples):
                half = 5 * (0.2969 * sqrt(x) - 0.126 * x - 0.3516 * x**2
                            + 0.2843 * x**3 - 0.1036 * x**4)
                centre = self.camber * 4 * x * (1 - x) / self.thickness
                points.append((x - 0.25, centre + side * half))
        return points

    def polar(self, alpha):
        # Approximate section coefficients. Smoothly round off the attached
        # lift curve before blending to a separated-flow plate at high angles.
        linear = 0.106 * alpha + self.lift_zero
        cap = (1.52 if linear > 0 else 1.12) if self.camber else 1.28
        transition = max(0, (abs(linear) - cap + 0.2) / 0.4)
        lift = min(abs(linear), cap) if transition >= 1 else abs(linear) - 0.2 * transition**2
        lift = lift if linear >= 0 else -lift
        bucket = 0.45 if self.camber else 0
        drag = self.drag_floor + 0.0065 * (lift - bucket)**2
        if self.camber:
            # Broaden the low-Cl cruise bucket. Preserve high-lift and stalled
            # drag. Smooth shoulders avoid a step across a flap transition.
            def shoulder(x):
                x = max(0., min(1., x))
                return x*x*(3-2*x)
            drag -= .00082 * shoulder((lift+.30)/.49) * shoulder((.74-lift)/.48)
        start = (cap + 0.2 - self.lift_zero * (1 if linear >= 0 else -1)) / 0.106
        t = max(0, min(1, (abs(alpha) - start) / (24 - start)))
        blend = t * t * (3 - 2 * t)
        angle = radians(alpha)
        return (
            mix(lift, 1.05 * sin(2 * angle), blend),
            mix(drag, 0.026 + 1.30 * sin(angle)**2, blend),
            mix(self.pitch, -0.33 * sin(angle), blend),
        )

    def serialize(self):
        # 1110 format, single Reynolds block with 25 editable parameters.
        peak, trough = (1.52, 1.12) if self.camber else (1.28, 1.28)
        params = (1.4, .106, self.lift_zero, -14, 13, 10, trough, peak,
                  0, .95, .88, self.drag_floor, .45 if self.camber else 0,
                  .0065, 2, 0, 0, 0, 0, -14, 14, .13, self.pitch, self.pitch, -.13)
        lines = ["I", "1110 Version", "1234 device type code",
                 f"{self.thickness:.6f}", "0.690000"]
        lines.extend(f"{x:8.5f} {y:8.5f}" for x, y in self.section())
        lines.extend(["1", " ".join(f"{v:.5f}" for v in params), "alpha cl cd cm:"])
        angles = [*range(-180, -20), *(i / 10 for i in range(-200, 201)), *range(21, 181)]
        for alpha in angles:
            cl, cd, cm = self.polar(alpha)
            lines.append(f"{alpha:6.1f} {cl:8.5f} {cd:8.5f} {cm:8.5f}")
        return "\n".join(lines) + "\n"


MAIN = Foil("SL-13.afl", 0.13, 0.023, 0.325, 0.0041, -0.071)
TAIL = Foil("SL-10.afl", 0.10, 0, 0, 0.006, 0)


@dataclass(frozen=True)
class Rib:
    span: float
    y: float
    leading: float
    chord: float
    incidence: float

    @property
    def quarter(self):
        return self.leading + self.chord / 4


# Mean line stations shared with the exterior. A 0.83 mm chord adjustment
# at x=3 closes the nominal projected area at 9.950 m².
ROOT = Rib(0, 0.12, 2.08, 0.78, 2.55)
MID = Rib(3, 0.21, 2.10, 0.68 - 0.005 / 6, 2.5)
OUTER = Rib(6, 0.31, 2.15, 0.50, 2.1)
KNEE = Rib(7.5, 0.39, 2.20, 0.34, 1.45)
TIP = Rib(8.8, 0.51, 2.26, 0.21, 0.6)
LET = Rib(9, 0.82, 2.42, 0.09, 0)
# Effective tail setting for this simulated downwash and airfoil combination.
# The initial nearly level setting needed almost full nose-down trim in XP12.
STAB = (Rib(0, 1.21, 6.26, .50, 2.91), Rib(1.15, 1.21, 6.42, .28, 2.91))
FIN = (Rib(0, .05, 5.79, 1.07, 0), Rib(0, 1.21, 6.27, .56, 0))

# The first 56-second glide used the lower wing and instrument layout.
# Keep that model reproducible for evaluating the original log only.
GLIDE_STATIONS = (ROOT, MID, OUTER, KNEE, TIP, LET, *STAB, *FIN)
# The revised planform shifts the area-weighted quarter chord 47 mm aft.
# First-order pitch-moment correction for the longer effective lift arm.
HIGH_STATIONS = (
    replace(ROOT, y=.408), replace(MID, y=.488),
    replace(OUTER, y=.630, leading=2.235), replace(KNEE, y=.815, leading=2.355),
    replace(TIP, y=1.145, leading=2.535), replace(LET, y=1.550, leading=2.945),
    replace(STAB[0], y=1.42, incidence=1.82), replace(STAB[1], y=1.435, incidence=1.82),
    replace(FIN[0], y=.189, leading=5.785, chord=1.075), replace(FIN[1], y=1.428))

# Axial station, centreline height, half width, half height. Sample the
# exterior's longitudinal loft at twenty stations, including canopy height.
HULL = [
    (0, 0, 0, 0), (.040, -.0145, .095, .0775), (.14, -.0215, .152, .1295),
    (.32, -.017, .201, .186), (.48, -.0105, .222, .2265),
    (.75, .013, .252, .288), (1.0, .0415, .280, .3435),
    (1.25, .078, .306, .398), (1.65, .111, .324, .444),
    (2.0, .1035, .304, .4275), (2.37, .0615, .251, .3545),
    (2.75, .0275, .199, .2695), (3.25, .020, .148, .183),
    (3.86, .024, .115, .124), (4.80, .0325, .090, .0895),
    (5.54, .0495, .077, .0745), (5.94, .069, .076, .089),
    (6.18, .067, .066, .112), (6.46, .0755, .047, .0855), (6.776, .088, 0, 0),
]


HIGH_HULL = HULL[:9] + [
    (2.0, .111, .304, .435), (2.37, .1345, .251, .3725),
    (2.75, .178, .199, .297), (3.25, .231, .148, .204),
    (3.86, .2545, .115, .1435), (4.80, .265, .090, .101),
    (5.54, .2635, .077, .0785), (5.94, .263, .076, .091),
    (6.18, .2525, .066, .1085), (6.46, .265, .047, .091), (6.776, .257, 0, 0),
]


class Properties(dict):
    """A property tree in the plain-text ACF serialization."""

    def group(self, path, **fields):
        for field, value in fields.items():
            self[f"{path}/_{field}"] = value

    def array(self, key, entries):
        self[key + "/count"] = len(entries)
        for index, value in enumerate(entries):
            self[f"{key}/{index}"] = value

    def grid(self, key, shape, sample):
        for axis, dim in zip("ijk", shape):
            self[f"{key}/{axis}_count"] = dim
        for indices in product(*(range(n) for n in shape)):
            self[key + "/" + ",".join(map(str, indices))] = sample(*indices)


def add_body(p, hull=HULL):
    key = "_body/0"
    p.group(key, part_specs_eq=1, part_specs_invis=1, part_specs_rmod=1,
            part_area_rule=1, part_cd=.039, part_rad=1.45,
            engn_for_body=-1, gear_for_body=-1, s_dim=len(hull), r_dim=18,
            part_x=0, part_y=0, part_z=0, descrip="JS3 pod and tailboom")

    def xyz(i, j, k):
        z, centre, w, h = hull[i]
        angle = (j if j < 9 else j - 1) * pi / 8
        return FT * (w * sin(angle), centre + h * cos(angle), z)[k]

    p.grid(key + "/_geo_xyz", (20, 18, 3), xyz)
    p.grid(key + "/_locked", (20, 18), lambda i, j: 0)


def add_surface(p, index, ribs, elements, foil, control=None):
    key = f"_wing/{index}"
    side = -1 if index % 2 == 0 and index != 10 else 1
    start, end = ribs[0], ribs[-1]
    dx = end.span - start.span
    dy = end.y - start.y
    dz = end.quarter - start.quarter
    dihedral = atan2(dy, dx)
    p.group(key, part_specs_eq=1, part_specs_invis=1, part_specs_rmod=1,
            part_x=side * start.span * FT, part_y=start.y * FT, part_z=start.quarter * FT,
            is_right_mult=side, els=elements, Croot=start.chord * FT, Ctip=end.chord * FT,
            semilen_SEG=hypot(dx, dy, dz) * FT, sweep_design=degrees(atan2(dz, hypot(dx, dy))),
            dihed_design=degrees(dihedral), engn_for_body=-2, gear_for_body=-2,
            s_dim=2 * elements, r_dim=14, foil_rat_mid_inner=.2, foil_rat_mid_outer=.8,
            foil_rat_rot=.1, foil_rat_tip=.9, afl_file_1=foil.name,
            afl_file_2=foil.name, afl_file_3=foil.name)
    # The inboard flap stops short of the fuselage.
    enabled = range(1 if index < 2 else 0, elements)
    for name in ("ailn1", "ailn2", "elev1", "elev2", "rudd1", "rudd2", "flap1", "flap2",
                 "sbrk1", "sbrk2", "spoi1", "spoi2", "slat1", "slat2", "yawbr",
                 "inc_ailn1", "inc_ailn2", "inc_elev1", "inc_elev2", "inc_rudd1",
                 "inc_rudd2", "inc_vect", "inc_trim"):
        values = [int(name == control and n in enabled) for n in range(10)]
        if name == "sbrk1" and index < 2:
            for n in range(elements):
                span = start.span + dx * (n + .5) / elements
                values[n] = int(1.35 <= span <= 2.93)
        p.array(f"{key}/_{name}", values)

    def station(t):
        x = start.span + dx * t
        a, b = start, end
        if len(ribs) == 3:
            a, b = (start, ribs[1]) if x < ribs[1].span else (ribs[1], end)
            t = (x - a.span) / (b.span - a.span)
        return Rib(x, mix(a.y, b.y, t), mix(a.leading, b.leading, t),
                   mix(a.chord, b.chord, t), mix(a.incidence, b.incidence, t))

    # Element boundaries are duplicated for Plane Maker's two rows per strip.
    rows = [station(min(i / elements, 1)) for i in range(11)]
    base = [mix(start.chord, end.chord, min(i / elements, 1)) for i in range(11)]
    p.array(key + "/_incidence", [station(min((i + .5) / elements, 1)).incidence for i in range(10)])
    p.array(key + "/_chord_for_RIB", [r.chord * FT for r in rows])
    p.array(key + "/_c_rat_for_RIB", [r.chord / c for r, c in zip(rows, base)])
    p.array(key + "/_c_off_for_RIB", [(r.quarter - start.quarter - dz * min(i / elements, 1)) * FT
                                       for i, r in enumerate(rows)])
    section = foil.section()

    def xyz(i, j, k):
        if i >= 2 * elements or j >= 14:
            return 0.0
        r = rows[(i + 1) // 2]
        s, h = section[j]
        theta = radians(r.incidence)
        normal = r.chord * (h * foil.thickness * cos(theta) - s * sin(theta))
        axial = r.chord * (s * cos(theta) + h * foil.thickness * sin(theta))
        return FT * (side * (r.span - normal * sin(dihedral)),
                     r.y + normal * cos(dihedral), r.quarter + axial)[k]

    p.grid(key + "/_geo_xyz", (20, 18, 3), xyz)
    p.grid(key + "/_locked", (20, 18), lambda i, j: 0)


def add_gear(p, reference=False):
    for i in range(10):
        p.group(f"_gear/{i}", gear_type=0)
    # Upper strut pivot, extension, wheel radius and half-width, in metres.
    for index, z, pivot, length, radius, width in (
        (0, 2.23, -.20, .23 if reference else .17, .175, .059),
        (1, 6.13, -.05 if reference else .127, .04, .085, .028),
    ):
        main = index == 0
        p.group(f"_gear/{index}", gear_type=2, gear_renders_geo=0, gear_brakes=int(main),
                gear_can_retract=int(main), gear_castors=0, cyc_time=1.3 if main else .1,
                gear_x=0, gear_y=FT * pivot, gear_z=FT * z, leg_len=FT * length,
                lonE=0, lonR=130 if main else 0, latE=0, latR=0, axiE=0, axiR=0,
                tire_radius=FT * radius, tire_swidth=FT * width, tire_psi=45 if main else 36,
                strut_preload_def=.01, strut_preload_frc=80 if main else 4,
                strut_max_wgt_def=.11 if main else .04, strut_max_wgt_frc=1250 if main else 100,
                damp=325 if main else 90)


def add_objects(p, objects=OBJECTS):
    p["_obja/count"] = len(objects)
    for i, (name, flags) in enumerate(objects):
        p.group(f"_obja/{i}", obj_flags=flags, v10_att_file_stl=name, v10_att_gear=-1,
                v10_att_body=-1, v10_att_wing=-1, v10_is_internal=int(name.endswith("_cockpit.obj")),
                v10_steers_with_gear=0, v10_att_phi_ref=0, v10_att_psi_ref=0, v10_att_the_ref=0,
                v10_att_x_acf_prt_ref=0, v10_att_y_acf_prt_ref=0, v10_att_z_acf_prt_ref=0)
    p.group("_slid/0", dataref_str="sim/cockpit2/switches/canopy_open",
            slider_has_dataref=1, slider_power=1, slider_time=2.3)


def add_airframe(p):
    p.group("acf", file_writer_version=124400, name="Jonker JS3 Rapture 18 m",
            manufacturer="Jonker Sailplanes", studio="Soaring Lab", author="Soaring Lab",
            descrip="Single-seat unpowered 18 m competition sailplane. Engineering prototype.",
            ICAO="GLID", callsign="SOARING", tailnum="N318SL", default_livery_name="Default",
            user_can_fly=1, ai_can_fly=0, is_glider=1, is_glossy=1,
            num_engn=0, num_prop=0, num_xmsn=0, m_fuel_max_tot=0,
            m_empty=318 * LB, m_max=600 * LB, cgY=.025 * FT, cgZ=CG * FT,
            cgX_lft=-.01, cgX_rgt=.01, cgZ_fwd=2.35 * FT, cgZ_aft=2.478 * FT,
            average_mac_acf=.610 * FT, manual_rad_gyr=0,
            Jxx_unitmass=2.24 * FT, Jyy_unitmass=1.15 * FT, Jzz_unitmass=2.51 * FT,
            wing_frac_mass=.48, wing_damp_rat=.6, wing_mid_dihed_per_g=.65,
            wing_frac_fuel=.5, Gpos=5.3, Gneg=2.65,
            Vne_kts=280/1.852, Vno_kts=207/1.852, Va_kts=207/1.852,
            Vfe1_kts=280/1.852, Vfem_kts=160/1.852, Vle_kts=180/1.852,
            Vs_kts=83/1.852, Vso_kts=76/1.852, Vbg_kts=115/1.852,
            stall_warn_aoa=12, has_get_tow=1, has_get_tow_new=1,
            gear_EQ=1, gear_pumps=1, gear_retract_protect=1, use_cus_gear_defs=0,
            brake_co=.62, roll_co=.024, brake_max_stopping_KTGS=110,
            h_eqlbm=.60 * FT, the_eqlbm=5.9, rad_alt_offset=-.55 * FT,
            max_atc_alt_ft=18000, no_default_chocks=1)
    p.array("acf/_get_tow", [0, -.352 * FT, 2.11 * FT])
    p.array("acf/_get_tow_new", [0, -.14 * FT, .16 * FT])
    # Compensated pilot station for a trimmed contest loading. There is
    # intentionally no implicit pilot offset when the user changes mass.
    p.array("acf/_fixed_max", [120 * LB] + [0] * 8)
    p.array("acf/_fixed_role", [0] * 9)
    p["acf/_fixed_name/count"] = 9
    p["acf/_fixed_name/0"] = "Pilot and trim weights"
    p.grid("acf/_fixed_ref", (9, 3), lambda i, j: (0, .025, CG)[j] * FT if i == 0 else 0)
    p.group("acf", jett_is_water=1, m_jett=158 * LB, water_drop_dep_time=1,
            water_scoop_dep_time=1)
    p.array("acf/_jett_xyz", [0, .12 * FT, CG * FT])


def add_controls(p):
    p.group("acf", ailn1_cratR=.245, ailn1_cratT=.245, ailn1_up=24, ailn1_dn=14, ailn1_flaps=.65,
            elev1_cratR=.32, elev1_cratT=.35, elev1_up=23, elev1_dn=16,
            rudd1_cratR=.32, rudd1_cratT=.36, rudd1_lf=30, rudd1_rt=30,
            flap_EQ=1, flap1_type=0, flap1_cratR=.245, flap1_cratT=.245,
            flap1_cl=.47, flap1_cd=.042, flap1_cm=-.102, flaps_johnson_bar=1,
            flap_detents=len(FLAPS)-1, flap_pumps=1, flap_ext_time=.9, flap_ret_time=.9,
            flap_speed_rat_at_0=1, flap1_max_sweep_rat=1, flap2_max_sweep_rat=1,
            sbrk_EQ=1, sbrk1_cratR=.22, sbrk1_cratT=.22, sbrk1_up_flit=85,
            sbrk1_up_grnd=85, speedbrake_ext_time=.85, speedbrake_ret_time=.85,
            speedbrake_size=30, no_hydro_force_mult_brakes=1, no_hydro_force_mult_flcons=1,
            elev_trim_time=5, ailn_trim_time=1, rudd_trim_time=1, trim_elev_elec_EQ=1,
            ptch_acft_up_trim_rat=.32, ptch_acft_dn_trim_rat=.35,
            ptch_max_full_def_KIAS=999, roll_max_full_def_KIAS=999, hdng_max_full_def_KIAS=999,
            using_new_v12_flying_stab_trim=1, con_smooth_ailn=1, con_smooth_elev=1, con_smooth_rudd=1)
    p.array("acf/_flap1_dn", list(FLAPS) + [0] * (12 - len(FLAPS)))
    for name in ("ailn1", "ailn2", "elev1", "elev2", "rudd1", "rudd2", "spoi1", "spoi2", "yawbr"):
        for suffix, value in (("v1", 0), ("v2", 999), ("rat1", 1), ("rat2", 1), ("max_sweep_rat", 1)):
            p[f"acf/_{name}_{suffix}"] = value


def add_cockpit(p):
    p.group("acf", cockpit_type=0, camera_fov_zoom=60, camera_offset_the=-13,
            deg_psi_per_deg_def=12, deg_the_per_deg_def=6, windshield_eff_factor=1,
            num_batteries=1, num_buses=1, num_generators=0, num_inverters=0,
            nom_bat_volt=12, battery_watt_hr_max=165,
            max_bat_amp=15, max_bat_temp=60, nom_gen_volt=14, max_gen_amp0=15,
            has_com_radios=1, vario_type=732, asi_is_kts=1, snd_kias=90,
            gyro_spooldown_time=45, gyro_spoolup_time=45, g1000_keyboard_EQ=-1)
    p.array("acf/_pe_xyz", [v * FT for v in PILOT])
    p.array("acf/_batt_power_rat", [sqrt(i/10) for i in range(11)])
    p.array("acf/_bus_bat_is_on", [0] * 8)
    p.array("acf/_cockpit_planned_vanish_y", [600] * 9)
    p["acf/_new_plot_XP3D_cock/0"] = 1
    p["acf/_new_plot_outer_acf/0"] = 1


def properties(reference=False):
    p = Properties()
    for key, count in dict(blad=16, body=39, engn=16, gear=10, lite=0,
                           obja=len(OBJECTS), prop=16, sbrk=4, slid=24, wing=48).items():
        p[f"_{key}/count"] = count
    add_body(p, HULL if reference else HIGH_HULL)
    stations = GLIDE_STATIONS if reference else HIGH_STATIONS
    for side in range(2):
        add_surface(p, side, stations[:2], 10, MAIN, "flap1")
        add_surface(p, 2 + side, stations[1:3], 8, MAIN, "flap1")
        add_surface(p, 4 + side, stations[2:5], 9, MAIN, "ailn1")
        add_surface(p, 6 + side, stations[4:6], 2, TAIL)
        add_surface(p, 8 + side, stations[6:8], 6, TAIL, "elev1")
    add_surface(p, 10, stations[8:], 6, TAIL, "rudd1")
    add_gear(p, reference=reference)
    add_objects(p, GLIDE_OBJECTS if reference else OBJECTS)
    add_airframe(p)
    add_controls(p)
    add_cockpit(p)
    if not reference:
        p.group("acf", cgY=.175*FT, h_eqlbm=.69*FT, the_eqlbm=7.98,
                rad_alt_offset=-.53*FT)
        p["acf/_fixed_ref/0,1"] = .175*FT
        # In 12.4.4 a 50 kg jettisonable load shifted CG by -0.27 m
        # despite _jett_xyz being at CG. Use a balanced payload station.
        p["acf/_jett_is_water"] = p["acf/_m_jett"] = 0
        for i,side in enumerate(("Left","Right"),1):
            p[f"acf/_fixed_name/{i}"] = side + " wing water"
            p[f"acf/_fixed_max/{i}"] = 79*LB
            p[f"acf/_fixed_ref/{i},0"] = (-2.4 if i==1 else 2.4)*FT
            p[f"acf/_fixed_ref/{i},1"] = .408*FT
            p[f"acf/_fixed_ref/{i},2"] = CG*FT
        p["acf/_get_tow/1"] = -.320*FT
    return p


def add_res(p):
    """Install the optional 40 kW SOLO-equivalent drive in a separate ACF.

    The station describes the deployed thrust line. The aircraft plugin owns
    mast movement and motor interlock. The native sim owns thrust and charge.
    """
    add_objects(p, (("../JS3_RES_cockpit.obj", 6149), *OBJECTS[1:-2], ("res.obj", 24), *OBJECTS[-2:]))
    hp = 40000 / 745.699872
    rpm = 4350
    # The two packs are represented as one equal-energy bank. 400 kg is
    # a provisional equipment-inclusive mass before the pilot station.
    p["acf/_fixed_max/1"] = p["acf/_fixed_max/2"] = 27.5*LB
    p.group("acf", name="Jonker JS3 RES 18 m", ICAO="GLID",
            descrip="JS3 RES self-launching electric glider, two-pack configuration.",
            m_empty=400 * LB, m_max=575 * LB,
            Vne_kts=270/1.852, Va_kts=195/1.852, Vno_kts=195/1.852, Vfe1_kts=270/1.852,
            num_engn=1, num_prop=1, num_xmsn=1,
            num_batteries=1, battery_watt_hr_max=7400, nom_bat_volt=384,
            max_bat_amp=145, max_bat_temp=60, nom_gen_volt=390, max_gen_amp0=1,
            green_lo_bat_volt=320, green_hi_bat_volt=384, red_hi_bat_amp=145,
            red_lo_bat_volt=300, red_hi_bat_volt=415, elec_drive_eta=.92,
            elec_regen_eta=.9, elec_regen_rat=0, elec_fuelP=1,
            RSC_idlespeed_ENGN=0, RSC_maxgreen_ENGN=4250, RSC_redline_ENGN=rpm,
            RSC_mingreen_ENGN=250, RSC_mingov_ENGN=250, RSC_mingov_FLT_ENGN=250,
            engine_friction_ratio=1, engine_rev_time_sec=.32, throt_max_fwd_nrm=1,
            throt_max_fwd_emr=1, throt_max_rev=0, throt_time_prop=.6,
            power_max_limit=hp, snd_rpm_eng=rpm, snd_rpm_prp=rpm,
            crit_alt_mtr=0, no_default_engine_fx=1, folding_prop_EQ=1,
            hide_prop_at_00_vect=1, hide_prop_at_90_vect=1, use_manual_prop_inc=1,
            prop_pitch_deg_per_sec=45, prop_pitch_deg_per_sec_unfeather=45,
            rotor_mi_rat=.15, fuel_intro_time_prop=1, fuel_intro_power_prop=1,
            spool_time_compressor_prop=1, max_xmsn_P=1, max_xmsn_T=1,
            starter_max_rpm_rat=.2, starter_torque_rat=.28, selective_ties=1,
            trans_loss_bearing=0, trans_loss_gearing=0, fadec_EQ_rpm_limit=1)
    for key in ("xmsn_of_engn", "xmsn_of_prop", "bus_eng_is_on"):
        p.array(f"acf/_{key}", [0] * 16)
    p.array("acf/_idle_rat", [1, 1])
    p.array("acf/_batt_power_rat", [0, .78, .90, .93, .945, .95, .96, .97, .98, .99, 1])

    hub = dict(part_x=0, part_y=1.30 * FT, part_z=2.75 * FT, part_psi=0, part_the=0)
    p.group("_engn/0", type="ELE", RSC_max_pwr_ENGN=rpm, RSC_redline_ENGN=rpm,
            power_max_limit=hp, thrust_max_limit=0, engn_clutch_EQ=0,
            engn_freewheels=0, engn_vector_EQ=0, burner_inc=0, **hub)
    p.array("_engn/0/_exhaust_os_xyz", [0, 0, 0])
    p.group("_prop/0", prop_type=0, num_blades=2, prop_dir=1, prop_gear_rat=1,
            rad_mod=1, prop_ducted=0, prop_clutch_EQ=0, prop_hotel_EQ=0,
            min_pitch=0, max_pitch=0, max_AOA_deg=90, des_Mach_limit=.88,
            des_kts_acf=55, des_rpm_prp=4070, des_AOA_pwr=3, des_AOA_root=5,
            des_AOA_tip=2, vectarmY_engn=0, vectarmZ_engn=0)

    # Own ten-element radial blade. Local geometry is relative to the hub,
    # unlike the absolute quarter-chord coordinates on the main wing.
    key = "_blad/0"
    radius = .6
    # Second prototype loads the outboard blade more heavily. The first
    # launch capture reached the speed limiter before using rated power.
    chord = [.058, .065, .077, .091, .103, .107, .105, .097, .086, .069, .036]
    p.group(key, part_specs_eq=0, part_specs_invis=1, part_specs_rmod=1, part_phi=0,
            engn_for_body=-2, gear_for_body=-2, s_dim=20, r_dim=14, is_right_mult=1,
            Croot=chord[0]*FT, Ctip=chord[-1]*FT, semilen_SEG=radius*FT,
            els=10, foil_rat_mid_inner=.25, foil_rat_mid_outer=.75,
            foil_rat_rot=0, foil_rat_tip=1, afl_file_1=MAIN.name,
            afl_file_2=MAIN.name, afl_file_3=MAIN.name, **hub)
    pitch = [degrees(atan2(35, 4070 * pi/30 * radius * ((i+.5)/10))) + 4.8 - .24*i
             + 3.3 * min(1, i/4)
             for i in range(10)]
    p.array(key + "/_incidence", pitch)
    p.array(key + "/_chord_for_RIB", [c * FT for c in chord])
    p.array(key + "/_c_rat_for_RIB", [c / mix(chord[0], chord[-1], i / 10) for i, c in enumerate(chord)])
    p.array(key + "/_c_off_for_RIB", [0] * 11)
    section = MAIN.section()

    def point(i, j, k):
        if j >= len(section):
            return 0.0
        n = (i + 1) // 2
        axial, height = section[j]
        height *= MAIN.thickness
        beta = radians(pitch[i // 2])
        return FT * (radius * n / 10, chord[n] * (height*cos(beta) + axial*sin(beta)),
                     chord[n] * (axial*cos(beta) - height*sin(beta)))[k]

    p.grid(key + "/_geo_xyz", (20, 18, 3), point)
    p.grid(key + "/_locked", (20, 18), lambda i, j: 0)


def acf(res=False, reference=False):
    p = properties(reference=reference)
    if res:
        add_res(p)
    lines = ["I", "1200 Version", "ACF", "", "PROPERTIES_BEGIN"]
    for key, value in sorted(p.items()):
        formatted = f"{value:.9f}" if isinstance(value, float) else str(value)
        lines.append(f"P {key} {formatted}")
    # Native instruments enable X-Plane's electrical and total-energy audio
    # instrumentation. The in-view 3D needles live in objects/cockpit.obj.
    lines += ["PROPERTIES_END", "PANEL_2D_BEGIN"]
    for key, name, y in (("ins_totalenergy_dec", "totalenergy_dec", 355), ("but_battery", "but_battery", 217)):
        lines += [f"{key} {name}.png", f"  POS 125.000000 {y:.6f}", "  DATAREF ",
                  "  LIGHT_MODE MECHANICAL", "  LIGHT_RHEOSTAT 0",
                  "  KEY_FRAME 0.000000 0.000000 1.000000", "  KEY_FRAME 1.000000 1.000000", ""]
    lines += ["PANEL_2D_END", "PANEL_3D_BEGIN", "PANEL_3D_END"]
    return "\n".join(lines) + "\n"


def generate():
    return {"JS3.acf": acf(), "JS3_RES.acf": acf(res=True),
            **{f"Airfoils/{foil.name}": foil.serialize() for foil in (MAIN, TAIL)}}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the committed artifacts without writing files")
    parser.add_argument("--reference", action="store_true", help="reproduce the original glide ACF in .sandbox only")
    args = parser.parse_args()
    if args.reference:
        original = OUTPUT.parents[1] / ".sandbox" / "reference" / "JS3.acf"
        original.parent.mkdir(parents=True, exist_ok=True)
        original.write_bytes(acf(reference=True).encode("ascii"))
        print(original)
        raise SystemExit(0)
    for path, content in generate().items():
        target = OUTPUT / path
        if args.check:
            if not target.is_file() or target.read_text(encoding="ascii") != content:
                raise SystemExit(f"{target} absent or out of date")
            print(f"Verified {path}")
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content.encode("ascii"))
            print(f"Wrote {path}")
