"""Local, read-only X-Plane telemetry to an isolated XCSoar instance."""
import base64
import datetime as dt
import http.client
import hashlib
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import threading
from urllib.parse import urlencode
from zipfile import BadZipFile, ZipFile

REFS = {
    "acf": "sim/aircraft/view/acf_relative_path",
    "glider": "sim/aircraft2/metadata/is_glider",
    "lat": "sim/flightmodel/position/latitude",
    "lon": "sim/flightmodel/position/longitude",
    "msl": "sim/flightmodel/position/elevation",
    "ground": "sim/flightmodel/position/groundspeed",
    "track": "sim/flightmodel/position/hpath",
    "tas": "sim/flightmodel/position/true_airspeed",
    "pressure": "sim/flightmodel2/position/pressure_altitude",
    "te": "sim/cockpit2/gauges/indicators/total_energy_fpm",
    "utc": "sim/time/zulu_time_sec",
    "day": "sim/time/local_date_days",
    "paused": "sim/time/paused",
}
HOME = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "SoaringLab"
LIFT_REFS = {key: "soaringlab/lift/" + key for key in
             ("visible", "placed", "latitude", "longitude")}


def sentence(body):
    check = 0
    for c in body.encode("ascii"):
        check ^= c
    return f"${body}*{check:02X}\r\n"


def coordinate(value, digits):
    minutes = round(abs(value)*60, 5)
    deg, minute = divmod(minutes, 60)
    return f"{int(deg):0{digits}d}{minute:08.5f}"


def stream(frame):
    when = dt.datetime(dt.date.today().year, 1, 1) + dt.timedelta(
        days=frame["day"], seconds=frame["utc"])
    clock = when.strftime("%H%M%S.%f")[:10]
    pos = ",".join([coordinate(frame["lat"],2), "N" if frame["lat"] >= 0 else "S",
                    coordinate(frame["lon"],3), "E" if frame["lon"] >= 0 else "W"])
    knots = frame["ground"] / .51444444444
    return (sentence(f"GPGGA,{clock},{pos},1,08,1.0,{frame['msl']:.1f},M,,M,,") +
            sentence(f"GPRMC,{clock},A,{pos},{knots:.2f},{frame['track']%360:.2f},{when:%d%m%y},,,A") +
            sentence(f"LXWP0,N,{frame['tas']*3.6:.2f},{frame['pressure']*.3048:.1f},{frame['te']*.00508:.2f},,,,,,,,")
            ).encode("ascii")


def read_sim(connection, route):
    connection.request("GET", "/api/v3/datarefs" + route)
    response = connection.getresponse()
    if response.status != 200:
        raise ValueError("X-Plane data unavailable")
    return json.loads(response.read())["data"]


def aircraft_key(value, glider=None):
    path = base64.b64decode(value).split(b"\0")[0].replace(b"\\", b"/").lower()
    if glider == 0 or not path.endswith(b".acf"):
        return None
    name = path.split(b"/")[-1]
    if name in (b"js3.acf", b"js3_res.acf"):
        return "JS3"
    if name == b"ask21.acf":
        return "ASK21"
    if glider == 1:
        return "Glider-" + hashlib.sha256(path).hexdigest()[:16]
    return None


def launch_aircraft():
    conn = http.client.HTTPConnection("127.0.0.1", 8086, timeout=1)
    try:
        keys = ("acf", "glider", "lat", "lon")
        found = read_sim(conn, "?" + urlencode([("filter[name]", REFS[k]) for k in keys]))
        ids = {item["name"]:item["id"] for item in found}
        acf, flag, lat, lon = [read_sim(conn, f"/{ids[REFS[k]]}/value") for k in keys]
        region = ("AUS_ADELAIDE.xcm" if abs(lat+34.9)<2 and abs(lon-138.5)<2 else
                  "ALPS.xcm" if abs(lat-45.7)<2 and abs(lon-7.37)<3 else None)
        return aircraft_key(acf, flag), region
    except (OSError, ValueError, TypeError, KeyError, http.client.HTTPException):
        return None, None
    finally:
        conn.close()


def practice_location():
    """One optional snapshot. Missing training data must never block the GPS feed."""
    connection = http.client.HTTPConnection("127.0.0.1", 8086, timeout=.45)
    try:
        names = dict(acf=REFS["acf"], glider=REFS["glider"], **LIFT_REFS)
        names["field"] = "soaringlab/lift/field"
        names["dynamic"] = "soaringlab/lift/dynamic"
        for i in range(2, 8):
            for axis in ("latitude", "longitude"):
                names[axis+str(i)] = f"soaringlab/lift/cell{i}/{axis}"
        records = read_sim(connection, "?" + urlencode([("filter[name]", name) for name in names.values()]))
        ids = {r["name"]: r["id"] for r in records}

        def read(key):
            return read_sim(connection, f"/{ids[names[key]]}/value")

        def visible():
            return read("visible") == 1 and read("placed") == 1

        if names["dynamic"] in ids and read("dynamic"):
            return None  # A launch-time CUP would go stale as the cores drift.
        if not aircraft_key(read("acf"), read("glider") if REFS["glider"] in ids else None) or not visible():
            return None
        lat, lon = read("latitude"), read("longitude")
        if (math.isfinite(lat) and math.isfinite(lon) and abs(lat) <= 90 and abs(lon) <= 180
                and visible()):
            if names["field"] in ids and read("field") == 1:
                cells = [(lat, lon)]
                for i in range(2, 8):
                    a, b = read("latitude"+str(i)), read("longitude"+str(i))
                    if not (abs(a) <= 90 and abs(b) <= 180):
                        return None
                    cells.append((a, b))
                return cells if visible() and read("field") == 1 else None
            return lat, lon
    except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException):
        return None
    finally:
        connection.close()


def thermal_cup(lat, lon):
    """XCSoar 7.46.1 WaypointReaderSeeYou.cpp requires exactly three decimals
    of arc minutes and recognizes a 'Hotspot' description as THERMAL_HOTSPOT.
    No fake elevation, airport, traffic, airspace warning or task point.
    """
    def angle(value, width, suffix):
        deg, minutes = divmod(round(abs(value) * 60000), 60000)
        return f"{deg:0{width}d}{minutes//1000:02d}.{minutes%1000:03d}{suffix[value >= 0]}"

    lat_cup = angle(lat, 2, "SN")
    lon_cup = angle(lon, 3, "WE")
    return ("name,code,country,lat,lon,elev,style,rwdir,rwlen,freq,desc\r\n"
            f'"SIM Thermal","SL-LIFT",,{lat_cup},{lon_cup},,1,,,,"Hotspot - Soaring Lab practice location at launch"\r\n'
            ).encode("ascii")


def launch_waypoints(data, old, settings, directory, location):
    """Prepare private, launch-scoped CUPs. XCSoar reads them once at startup.

    Preserve user.cup, user waypoint selections, and embedded airport coverage.
    Adding any explicit waypoint file disables the XCM fallback in XCSoar's
    WaypointGlue::LoadWaypoints, so include its two possible sources explicitly.
    """
    prior = {k: v.strip('"') for k, _, v in (line.partition("=") for line in old)}
    previous_files = prior.get("WPFileList", "").split("|")
    prefix = re.escape(data.as_posix())
    managed = re.compile(rf"(?:%LOCAL_PATH%|{prefix})/sl-lift-[a-z0-9_]+/"
                         r"(?:thermal\.cup|waypoints\.(?:cup|xcw))", re.I)
    files = [p for p in previous_files if p and not managed.fullmatch(p.replace("\\", "/"))]
    if len(files) != len([p for p in previous_files if p]):
        settings["WPFileList"] = "|".join(files)
    if location is None or directory is None:
        return

    def add(name, contents):
        path = directory / name
        with path.open("xb") as output:
            output.write(contents)
        files.append("%LOCAL_PATH%\\" + directory.name + "\\" + name)

    map_file = settings.get("MapFile") or prior.get("MapFile")
    if map_file and not files and not any(prior.get(k) for k in
            ("WatchedWPFileList", "WPFile", "AdditionalWPFile", "WatchedWPFile")):
        # Only read the managed map directory. Never open a network share.
        path = Path(map_file.replace("\\", "/").removeprefix("%LOCAL_PATH%/"))
        if not path.is_absolute():
            path = data / path
        if path.parent != data / "maps" or path.is_symlink():
            return
        if path.is_file():
            with ZipFile(path) as archive:
                for name in ("waypoints.xcw", "waypoints.cup"):
                    if name in archive.namelist():
                        if archive.getinfo(name).file_size > 16 * 1024 * 1024:
                            return
                        add(name, archive.read(name))
    if isinstance(location, list):
        rows = []
        for number, point in enumerate(location, 1):
            header, row = thermal_cup(*point).decode("ascii").splitlines()
            rows.append(row.replace("SIM Thermal", f"SIM Thermal {number}").replace("SL-LIFT", f"SL-L{number}"))
        add("thermal.cup", ("\r\n".join([header, *rows]) + "\r\n").encode("ascii"))
    else:
        add("thermal.cup", thermal_cup(*location))
    listing = "|".join(files)
    # The pinned Windows loader reads this setting into a MAX_PATH buffer.
    if len(listing.encode("utf-8")) < 260:
        settings["WPFileList"] = listing


def feed(client, stop, expected=None):
    conn = http.client.HTTPConnection("127.0.0.1",8086,timeout=2)
    try:
        available = read_sim(conn, "?" + urlencode([("filter[name]",r) for r in REFS.values()]))
        ids = {r["name"]:r["id"] for r in available}
        last = None
        while not stop.is_set():
            frame = {k: read_sim(conn, f"/{ids[name]}/value") for k,name in REFS.items()}
            actual = aircraft_key(frame["acf"], frame["glider"])
            if actual and expected and actual != expected:
                status = "Reopen XCSoar for new glider"
                last = None
            elif actual:
                if frame["utc"] != last:
                    client.sendall(stream(frame))
                    last = frame["utc"]
                status = "Paused" if frame["paused"] else "Connected"
                if actual.startswith("Glider-"):
                    status = "Connected · check polar"
            else:
                status = "Load a glider"
                last = None
            report(status)
            stop.wait(.5)
    finally:
        conn.close()


def configure(data, port, directory=None, location=None, aircraft="JS3", region=None):
    (data / "profiles").mkdir(parents=True, exist_ok=True)
    known = aircraft in ("JS3", "ASK21")
    if not known and not re.fullmatch(r"Glider-[0-9a-f]{16}", aircraft):
        raise ValueError("Invalid glider profile")
    profile = data / "profiles" / ("SoaringLab.prf" if known else aircraft+".prf")
    settings = dict(DeviceA="LX", PortType="tcp_client", PortEnabled=1, PortIPAddress="127.0.0.1",
                    PortTCPPort=port, PortSyncFromDevice=0, PortSyncToDevice=0,
                    SkyLinesTrackingEnabled=0, LiveTrack24Enabled=0, EnableFlightLogger=0, AutoLogger=2,
                    EnableNMEALogger=0, HideQuickGuideDialogOnStartup=1)
    # PolarStore.cpp in the bundled XCSoar 7.46.1 source, in XCSoar units.
    if aircraft == "ASK21":
        settings.update(AircraftReg="SL-ASK", AircraftType="Schleicher ASK 21",
                        PolarName="ASK-21", PolarInformation="468,0,74.1,-0.67,101.9,-0.90,166.7,-2.68,17.95,50.0")
    elif aircraft == "JS3":
        settings.update(AircraftReg="N318SL", AircraftType="JS3 Rapture 18m",
                        PolarName="JS-3 (18m)", PolarInformation="398,158,100,-0.55,130,-0.72,160,-1.12,9.95,57.5")
    old = profile.read_text(encoding="utf-8").splitlines() if profile.exists() else []
    # On the cockpit display the bundled release notes obscure the moving map.
    # Leave disclaimer acceptance to the pilot and respect explicit news settings.
    if not any(line.startswith("LastSeenNewsVersion=") for line in old):
        settings['LastSeenNewsVersion']='7.46.1'
    prior = next((s.partition("=")[2].strip('"') for s in old if s.startswith('MapFile=')), "")
    if (region and (data / "maps" / region).is_file() and
            prior.replace("\\", "/").split("/")[-1] in ("", "ALPS.xcm", "AUS_ADELAIDE.xcm")):
        settings["MapFile"] = str(data / "maps" / region)
    elif (data / "maps" / "ALPS.xcm").is_file() and not prior:
        settings["MapFile"] = str(data / "maps" / "ALPS.xcm")
    try:
        launch_waypoints(data, old, settings, directory, location)
    except (OSError, ValueError, BadZipFile, RuntimeError):
        # A damaged map or unavailable marker should not disable live instruments.
        pass
    keep = [line for line in old if line.partition("=")[0] not in settings]
    keep.extend(f'{key}="{value}"' for key,value in settings.items())
    profile.write_text("\n".join(keep)+"\n",encoding="utf-8")
    return profile


previous = None
def report(message):
    global previous
    if previous != message:
        print(message, flush=True)
        previous = message


def serve(server, stop, expected):
    server.settimeout(1)
    while not stop.is_set():
        try:
            client, _ = server.accept()
        except socket.timeout:
            continue
        except OSError:
            break
        with client:
            client.settimeout(1)
            while not stop.is_set():
                try:
                    feed(client,stop,expected)
                except (OSError, ValueError, KeyError, http.client.HTTPException):
                    report("Waiting for X-Plane")
                    if stop.wait(2):
                        break
                    try:
                        if client.send(b"\r\n") == 0:
                            break
                    except OSError:
                        break


def start(exe, standalone=False):
    data = HOME / "XCSoarData"
    pid = HOME / "xcsoar.pid"
    stop = threading.Event()
    data.mkdir(parents=True, exist_ok=True)
    with socket.socket() as server, tempfile.TemporaryDirectory(prefix="sl-lift-", dir=data) as folder:
        server.bind(("127.0.0.1",0))
        server.listen(1)
        aircraft, region = launch_aircraft()
        aircraft = aircraft or "JS3"
        profile = configure(data, server.getsockname()[1], Path(folder), practice_location(), aircraft, region)
        if not standalone:
            def listen():
                sys.stdin.readline()
                stop.set()
            threading.Thread(target=listen,daemon=True).start()
        threading.Thread(target=serve,args=(server,stop,aircraft),daemon=True).start()
        process = subprocess.Popen([str(exe), "-datapath="+str(data), "-profile="+str(profile),
                                    "-fly", "-640x960"],cwd=exe.parent,stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        pid.write_text(str(process.pid),encoding="ascii")
        report("Open in XCSoar")
        try:
            while process.poll() is None and not stop.wait(.35):
                pass
        finally:
            stop.set()
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=4)
            if pid.exists() and pid.read_text(encoding="ascii")==str(process.pid):
                pid.unlink()


if __name__=="__main__":
    start(Path(sys.argv[1]).resolve(), "--standalone" in sys.argv)
