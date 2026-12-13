"""Developer-only import of a flight recorded in the companion RL simulator."""
import json
import sys
from pathlib import Path
import numpy as np

with np.load(sys.argv[1], allow_pickle=False) as d:
    metadata = json.loads(str(d["row"]))
    assert metadata["seed"] == 96160019 and metadata["seconds"] == len(d["trace"])
    assert list(d["fields"][:7]) == ["x","y","alt","bank","speed","heading","climb"]
    rows = [[t, *np.round(data[[0,1,2,3,4,6]], 3).tolist()]
            for t, data in enumerate(d["trace"][:901])]
Path("engine/reference.json").write_text(json.dumps({
    "version": 1, "source": "Glider Soaring RL", "type": "simulation",
    "aircraft": "ASK 21", "seed": metadata["seed"], "run": metadata["fingerprint"],
    "columns": ["second", "east_m", "north_m", "altitude_m", "bank_deg", "airspeed_ms", "climb_ms"],
    "samples": rows}, allow_nan=False, separators=(",",":")), encoding="utf-8")
