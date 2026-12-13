"""Read-only offline replay service. Parent stdin EOF also ends this process."""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COLUMNS = ["second", "east_m", "north_m", "altitude_m", "bank_deg", "airspeed_ms", "climb_ms"]


def validate(scenario, flight):
    if (scenario["version"] != 1 or flight["version"] != 1 or
            scenario["frame"] != "local_m" or scenario["recording"] != "reference.json" or
            scenario["timebase"] != "simulation_seconds" or flight["columns"] != COLUMNS):
        raise ValueError("Unsupported scenario or sample format")
    rows = flight["samples"]
    if not rows or scenario["start"] != 0 or scenario["end"] != len(rows)-1:
        raise ValueError("Recording length mismatch")
    for second, row in enumerate(rows):
        if (len(row) != len(COLUMNS) or row[0] != second or
                not all(type(v) in (int,float) and math.isfinite(v) for v in row)
                or row[4] < -180 or row[4] > 180 or row[5] < 0):
            raise ValueError(f"Invalid telemetry at {second}s")


def load():
    scenario, flight = [json.loads((ROOT / name).read_text(encoding="utf-8"))
                        for name in ("scenario.json", "reference.json")]
    validate(scenario, flight)
    return dict(scenario=scenario, **flight)


if __name__ == "__main__":
    flight = load()
    for command in sys.stdin:
        if command.strip() == "load":
            print(json.dumps(flight, allow_nan=False, separators=(",",":")), flush=True)
        elif command.strip() == "quit":
            break
