"""Offline speed/sink comparison. Never starts or writes to the simulator."""

from argparse import ArgumentParser
import csv
from hashlib import sha256
import json
from math import cos, isfinite, pi, radians, sqrt
from pathlib import Path
from statistics import fmean


HERE = Path(__file__).resolve().parent
M = .3048
G = 9.80665
SOURCE = "https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/Polar/PolarStore.cpp"
# Positive sink, km/h and m/s. Three published performance points per aircraft.
REF = {
    "JS3": (398, ((100, .55), (130, .72), (160, 1.12))),
    "ASK21": (468, ((74.1, .67), (101.9, .90), (166.7, 2.68))),
}
COLORS = {"JS3": "#006e75", "ASK21": "#ad5225"}
LABELS = {"JS3": "JS3 18 m", "ASK21": "ASK 21"}
FIRST_GLIDE = "a27bead15226662fcaa66edad9baaeb9f56325471e26c340d1b3bbe789eed00a"
FIRST_ACF = "5c884c1c99b4173b2d835f07567b49379321a3ad656b4c28a50c12b9ef5183aa"


def reference(model, speed):
    """Quadratic through the three anchors. Never extrapolate beyond them."""
    _, points = REF[model]
    if speed < points[0][0] or speed > points[-1][0]:
        return None
    return sum(y * (speed-x1) * (speed-x2) / ((x-x1) * (x-x2))
               for (x, y), (x1, _), (x2, _) in
               ((points[i], points[i-1], points[i-2]) for i in range(3)))


def read_profile(path):
    lines = path.read_text("ascii").splitlines()
    start = lines.index("alpha cl cd cm:") + 1
    rows = [tuple(map(float, line.split())) for line in lines[start:start+721]]
    attached = [(cl, cd) for angle, cl, cd, cm in rows if -6 <= angle <= 12]
    def drag(target):
        for (a, lo), (b, hi) in zip(attached, attached[1:]):
            if a <= target <= b and b > a:
                return lo + (hi-lo) * (target-a) / (b-a)
        return None
    return drag


class Estimate:
    """A comparable clean drag buildup from the two installed ACFs."""

    def __init__(self, acf, root, model):
        self.model = model
        self.hashes = {}

        def fingerprint(file):
            self.hashes[file.name] = sha256(file.read_bytes()).hexdigest()

        fingerprint(acf)
        p = {k: v for line in acf.read_text("utf-8", errors="replace").splitlines()
             if line.startswith("P ") for k, _, v in [line[2:].partition(" ")]}

        def profile(i, j):
            name = Path(p[f"_wing/{i}/_afl_file_{j}"]).name
            path = acf.parent / "Airfoils" / name
            if not path.exists():
                path = root / "Airfoils" / name
            fingerprint(path)
            return read_profile(path)

        self.drag = profile(0, 1)
        self.area = self.span = self.parasite_area = 0.0
        for i in range(11):
            key = f"_wing/{i}/_"
            if p.get(key + "part_specs_eq") != "1":
                continue
            def wing(name):
                return float(p[key + name])
            n = int(wing("els"))
            c = [M * wing(f"chord_for_RIB/{j}") for j in range(n + 1)]
            width = M * wing("semilen_SEG") * cos(radians(wing("sweep_design")))
            if i < 8:
                width *= cos(radians(wing("dihed_design")))
            area = width * (sum(c) - .5 * (c[0] + c[-1])) / n
            if i < 8:
                self.span += width
                self.area += area
                if i < 2:
                    # Add the projected centre section once across both halves.
                    gap = M * abs(wing("part_x"))
                    self.span += gap
                    self.area += gap * c[0]
            else:
                self.parasite_area += area * fmean(profile(i, j)(0) for j in (1, 2, 3))
        for i in range(int(p["_body/count"])):
            key = f"_body/{i}/_"
            if p.get(key + "part_specs_eq") != "1":
                continue
            # Integrate the closed cross-section of each body and fairing.
            areas = []
            for a in range(int(p[key + "s_dim"])):
                section = [(M * float(p[key + f"geo_xyz/{a},{b},0"]),
                            M * float(p[key + f"geo_xyz/{a},{b},1"]))
                           for b in range(int(p[key + "r_dim"]))]
                areas.append(.5 * abs(sum(x*v - y*u for (x, y), (u, v)
                                           in zip(section, section[1:] + section[:1]))))
            self.parasite_area += float(p[key + "part_cd"]) * max(areas)
        if not 15 < self.span < 20 or not 8 < self.area < 20:
            raise ValueError(f"Unexpected {model} wing dimensions. Check ACF version.")

    def sink(self, kph):
        speed = kph / 3.6
        cl = REF[self.model][0] * G / (.5 * 1.225 * speed**2 * self.area)
        cd = self.drag(cl)
        if cd is None:
            return None
        induced = cl**2 / (pi * .94 * self.span**2 / self.area)
        return speed * (cd + self.parasite_area / self.area + induced) / cl


def read_glide(capture):
    """Use one contiguous steady segment, never splice disjoint samples."""
    if capture.get("status") != "complete":
        raise ValueError("Incomplete capture")
    rows = capture["samples"]
    names = {r["aircraft"].replace("\\", "/").split("/")[-1].upper() for r in rows}
    if len(names) != 1 or next(iter(names)) not in ("JS3.ACF", "ASK21.ACF"):
        raise ValueError("Expected one unpowered JS3 or stock ASK 21")
    model = next(iter(names)).split(".")[0]
    best, current = [], []
    for row in rows:
        if any(row[k] for k in ("paused", "overridden", "replay", "tow", "on_ground")) or (
            abs(row["roll_deg"]) > 5 or row["agl_m"] < 200 or row["airbrakes"] > .01 or
            abs(row["wind_vertical_mps"]) > .1 or row["tas_mps"] < 15 or row["ias_kt"] < 35 or
            (model == "JS3" and (row["gear"] > .01 or abs(row["flap_deg"]) > .3))
        ):
            current = []
            continue
        if current:
            dt = row["time_s"] - current[-1]["time_s"]
            if (not 0 < dt <= 1 or abs(row["msl_m"] - current[-1]["msl_m"]) > 10 or
                    abs(row["mass_kg"] - current[0]["mass_kg"]) > 1):
                current = []
        current.append(row)
        while max(r["ias_kt"] for r in current) - min(r["ias_kt"] for r in current) > 2.0:
            current.pop(0)
        if not best or current[-1]["time_s"] - current[0]["time_s"] > best[-1]["time_s"] - best[0]["time_s"]:
            best = current.copy()
    if not best or best[-1]["time_s"] - best[0]["time_s"] < 30:
        raise ValueError("No 30 s clean segment within 2 kt IAS spread")
    t = [row["time_s"] for row in best]
    h = [row["msl_m"] + row["tas_mps"]**2 / (2 * G) for row in best]
    centre = fmean(t)
    # Regression over all samples suppresses short-period speed/height exchange.
    raw = -sum((a-centre) * b for a, b in zip(t, h)) / sum((a-centre)**2 for a in t)
    mass = fmean(r["mass_kg"] for r in best)
    scale = sqrt(REF[model][0] / mass)
    speed = fmean(r["ias_kt"] * 1.852 for r in best) * scale
    density = fmean(r["ias_kt"] * 1.852 / 3.6 / r["tas_mps"] for r in best)
    sink = raw * density * scale
    target = reference(model, speed)
    if not all(isfinite(x) for x in (speed, sink, raw, mass)) or target is None:
        raise ValueError("Outside reference speed interval or invalid input")
    return dict(model=model, start_s=t[0], duration_s=t[-1]-t[0], mass_kg=mass,
                equivalent_kmh=speed, measured_te_mps=raw, density_factor=density,
                equivalent_sink_mps=sink, reference_mps=target, residual_mps=sink-target,
                residual_pct=100*(sink/target-1))


def svg(models, flights):
    def x(v): return 94 + (v - 70) * 10.25
    def y(s): return 155 + s * 129
    def text(a, b, s, size=15, color="#385065", weight=450, align="start"):
        return (f'<text x="{a}" y="{b}" text-anchor="{align}" font-size="{size}" '
                f'font-weight="{weight}" fill="{color}">{s}</text>')
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="655" viewBox="0 0 1200 655" font-family="Segoe UI, Arial, sans-serif" role="img">',
           '<title>JS3 and ASK 21 speed versus equivalent sink rate</title>',
           '<rect width="1200" height="655" fill="#f9fbfd"/>',
           text(46, 42, "SOARING LAB   /   X-PLANE 12", 13, "#416071", 650),
           text(1119, 42, "FLIGHT MODEL COMPARISON", 13, "#416071", 650, "end"),
           text(46, 88, "Still-air sink at reference mass", 36, "#13293c", 680),
           text(46, 122, "JS3 18 m  ·  398 kg", 19, COLORS["JS3"], 650),
           text(255, 122, "ASK 21  ·  468 kg", 19, COLORS["ASK21"], 650),
           '<path d="M605 116h34" stroke="#385065" stroke-width="3"/>',
           '<circle cx="622" cy="116" r="4" fill="#fff" stroke="#385065" stroke-width="2"/>',
           text(649, 121, "XCSoar fit", 16),
           '<path d="M761 116h34" stroke="#385065" stroke-width="3" stroke-dasharray="8 5"/>',
           text(805, 121, "ACF estimate", 16),
           '<path d="M953 109l7 7 -7 7 -7 -7Z" fill="#385065"/>',
           text(969, 121, "Recorded glide", 16),
           text(15, 160, "m/s", 14)]
    for v in range(70, 171, 10):
        out += [f'<path d="M{x(v)} 155v387" stroke="#dce5ea"/>',
                text(x(v), 566, str(v), align="middle")]
    for n in range(7):
        out += [f'<path d="M94 {y(n/2)}h1025" stroke="#dce5ea"/>',
                text(76, y(n/2)+5, f"{n/2:.1f}", align="end")]
    for model, estimate in models.items():
        color = COLORS[model]
        pts = REF[model][1]
        for curve, style in [(estimate.sink, 'stroke-dasharray="9 6" stroke-width="2.6"'),
                             (lambda v: reference(model, v), 'stroke-width="3.7"')]:
            v0, v1 = pts[0][0], pts[-1][0]
            path = []
            for n in range(251):
                v = v0 + (v1 - v0) * n / 250
                sink = curve(v)
                if sink is not None:
                    path.append(f"{x(v):.2f},{y(sink):.2f}")
            out.append(f'<polyline points="{" ".join(path)}" stroke="{color}" fill="none" {style}/>')
        for v, s in pts:
            out.append(f'<circle cx="{x(v)}" cy="{y(s)}" r="5" fill="#fff" stroke="{color}" stroke-width="3"/>')
    for row in flights:
        px, py = x(row["equivalent_kmh"]), y(row["equivalent_sink_mps"])
        color = COLORS[row["model"]]
        out.append(f'<path d="M{px} {py-9}l9 9 -9 9 -9 -9Z" fill="{color}" stroke="#fff" stroke-width="2"/>')
        if len(flights) == 1:
            right = px < 830
            out.append(text(px+(10 if right else -10), py-20,
                            f'{row["duration_s"]:.1f} s recorded  ·  {row["equivalent_sink_mps"]:.3f} m/s',
                            15, color, 650, "start" if right else "end"))
    note = ("The recorded JS3 point predates the high-wing revision. Dashed curves use the current files."
            if any(row["sha256"] == FIRST_GLIDE for row in flights)
            else "Dashed curves are analytical estimates, independent of recorded flights.")
    out += [text(606, 595, "Equivalent airspeed (km/h)", 16, align="middle"),
            text(46, 633, "Positive sink increases downwards. Circles mark published anchors. " + note, 14),
            "</svg>"]
    return "\n".join(out) + "\n"


def report(root, paths, output):
    stock = root / "Aircraft/Laminar Research/Schleicher ASK 21/ASK21.acf"
    models = {"JS3": Estimate(HERE.parent / "JS3/JS3.acf", root, "JS3"),
              "ASK21": Estimate(stock, root, "ASK21")}
    output.mkdir(parents=True, exist_ok=True)
    flights, excluded = [], []
    for path in paths:
        try:
            row = read_glide(json.loads(path.read_text("utf-8")))
            digest = sha256(path.read_bytes()).hexdigest()
            flights.append(dict(file=path.name, sha256=digest,
                                recorded_acf_sha256=FIRST_ACF if digest == FIRST_GLIDE else None, **row))
        except ValueError as exc:
            excluded.append(f"{path.name} — {exc}")
    summary = ["# JS3 and stock ASK 21 · Still-air comparison", "",
               "![Sink polar and measured flight points](comparison.svg)", ""]
    if flights:
        summary += ["## Measured performance", "",
                    "Equivalent sink accounts for air density and reference mass. Negative differences indicate less sink than the XCSoar curve.", "",
                    "| Aircraft | Speed (km/h) | Measured TE sink (m/s) | Equivalent sink (m/s) | XCSoar (m/s) | Difference | Interval (s) |",
                    "|---|---:|---:|---:|---:|---:|---:|"]
        for row in flights:
            label=LABELS[row['model']]+(' · earlier geometry' if row['sha256']==FIRST_GLIDE else '')
            summary.append(f'| {label} | {row["equivalent_kmh"]:.1f} | {row["measured_te_mps"]:.3f} | '
                           f'{row["equivalent_sink_mps"]:.3f} | {row["reference_mps"]:.3f} | '
                           f'{row["residual_pct"]:+.1f}% | {row["duration_s"]:.1f} |')
    summary += ["", "## Recorded glides", ""]
    if flights:
        for row in flights:
            if row["sha256"] == FIRST_GLIDE:
                summary += ["**Earlier JS3 geometry.** This log predates the higher wing, revised sweep, tail, landing gear "
                            "and trim. The dashed curves use the current aircraft files. Repeat the glide before attributing "
                            "this result to the revised aircraft.", ""]
            summary += [f'**{LABELS[row["model"]]} · {row["file"]}**',
                        f'Starting at {row["start_s"]:.1f} s, the clean interval lasted {row["duration_s"]:.1f} s '
                        f'at {row["mass_kg"]:.1f} kg. Total-energy sink was {row["measured_te_mps"]:.3f} m/s. '
                        f'At sea level and reference mass the estimate is **{row["equivalent_sink_mps"]:.3f} m/s '
                        f'at {row["equivalent_kmh"]:.1f} km/h**. The XCSoar fit gives {row["reference_mps"]:.3f} m/s. '
                        f'The residual is {row["residual_mps"]:+.3f} m/s ({row["residual_pct"]:+.1f}%).', ""]
    for model in models:
        if not any(row["model"] == model for row in flights):
            summary += [f"**{LABELS[model]}** has no qualifying simulator capture.", ""]
    if excluded:
        summary += ["### Excluded captures", "", *("- " + e for e in excluded), ""]
    summary += ["## Analytical estimates", "",
                "These estimates use local aircraft data. They do not measure X-Plane’s flight model. "
                "Positive residuals mean faster descent than the reference.", "",
                "| Aircraft | Mass (kg) | Speed (km/h) | XCSoar (m/s) | Estimate (m/s) | Residual (m/s) | Difference |",
                "|---|---:|---:|---:|---:|---:|---:|"]
    with (output / "curves.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["aircraft", "mass_kg", "speed_kmh", "xcsoar_fit_mps", "acf_estimate_mps",
                         "residual_mps", "residual_pct", "estimated_glide_ratio"])
        for model, estimate in models.items():
            mass, points = REF[model]
            anchors = {v for v, _ in points}
            for v in sorted(anchors.union(range(70, 171))):
                target, sink = reference(model, v), estimate.sink(v)
                if target is None or sink is None:
                    continue
                residual, pct = sink-target, 100*(sink/target-1)
                writer.writerow([model, mass, v] + [round(n, 6) for n in
                                (target, sink, residual, pct, v/3.6/sink)])
                if v in anchors:
                    summary.append(f"| {LABELS[model]} | {mass} | {v:g} | {target:.3f} | {sink:.3f} | {residual:+.3f} | {pct:+.1f}% |")
    summary += ["", "## Both aircraft at the same speed", "",
                "Each row uses the stated reference mass for each aircraft. Glide ratio is speed divided by sink. "
                "The table is a comparison of the two offline models, independent of the recorded point above.", "",
                "| Speed (km/h) | JS3 sink (m/s) | JS3 glide ratio | ASK 21 sink (m/s) | ASK 21 glide ratio |",
                "|---:|---:|---:|---:|---:|"]
    for v in (100, 110, 120, 130, 140, 150, 160):
        a, b = models["JS3"].sink(v), models["ASK21"].sink(v)
        if a and b:
            summary.append(f"| {v} | {a:.3f} | {v/3.6/a:.1f} | {b:.3f} | {v/3.6/b:.1f} |")
    summary += ["", "## Method and limits", "",
                f"Reference curves are quadratic interpolations of the three [ASK 21]({SOURCE}#L75) and "
                f"[JS3 18 m]({SOURCE}#L155) points in XCSoar 7.46.1. Each stops at its outer anchors.",
                "", "The offline estimate uses the projected wing strips and root gap, one representative root-section drag table, "
                "body and fairing frontal areas, zero-lift tail drag and induced drag with the same assumed 0.94 span efficiency. "
                "Density is 1.225 kg/m³. Gear drag, interference, trim drag, local Reynolds variation and flap changes are omitted. "
                "The ASK 21 estimate may be optimistic, especially with its fixed wheel. The two reference masses differ.",
                "", "Recorded points use a least-squares slope of altitude plus true airspeed squared divided by twice gravity. "
                "The IAS/TAS ratio approximates the density correction for sink. Both IAS and corrected sink scale by "
                "the square root of reference mass divided by measured mass. Each log contributes its longest clean interval of "
                "at least 30 seconds, at most 2 kt IAS spread and 5° bank, vertical wind within ±0.1 m/s, no tow, no pauses, "
                "no replay or position override, stowed airbrakes and neutral flap with gear up for JS3. "
                "The local vertical wind reading alone cannot rule out all atmospheric lift.",
                "", "Repeat each speed in opposite directions under controlled weather before tuning. "
                "One glide cannot establish a complete measured polar. "
                "The [CSV](curves.csv) contains estimates only. [Evidence](evidence.json) includes source hashes and recorded results."]
    (output / "comparison.svg").write_text(svg(models, flights), encoding="utf-8")
    (output / "report.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    evidence = {"reference": SOURCE, "local_source_sha256": {k: m.hashes for k, m in models.items()},
                "flights": flights, "excluded": excluded}
    (output / "evidence.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    print(output / "report.md")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--xplane", default=Path("C:/X-Plane 12"), type=Path)
    cli.add_argument("--output", default=HERE / "benchmark", type=Path)
    cli.add_argument("logs", nargs="*", type=Path)
    args = cli.parse_args()
    docs=HERE.parents[1]/"docs"
    defaults=[docs/"js3-high-wing.json", *sorted(docs.glob("js3-speed-*.json")), docs/"ask21-glide.json"]
    report(args.xplane, args.logs or [path for path in defaults if path.exists()], args.output)
