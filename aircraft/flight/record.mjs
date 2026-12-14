// Node 24. Read-only flight-test capture. Loopback GET only.
import { mkdir, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const server = "127.0.0.1:8086/api/v3";
export const fields = {
  aircraft: "sim/aircraft/view/acf_relative_path",
  time_s: "sim/time/total_flight_time_sec",
  paused: "sim/time/paused",
  replay: "sim/operation/prefs/replay_mode",
  overridden: "sim/operation/override/override_planepath",
  on_ground: "sim/flightmodel/failures/onground_any",
  tow: "sim/flightmodel2/misc/tow_in_progress",
  mass_kg: "sim/flightmodel/weight/m_total",
  ballast_kg: "sim/flightmodel/weight/m_stations",
  latitude_deg: "sim/flightmodel/position/latitude",
  longitude_deg: "sim/flightmodel/position/longitude",
  msl_m: "sim/flightmodel/position/elevation",
  agl_m: "sim/flightmodel/position/y_agl",
  roll_deg: "sim/flightmodel/position/phi",
  pitch_deg: "sim/flightmodel/position/theta",
  trim: "sim/cockpit2/controls/elevator_trim",
  pitch_rate: "sim/flightmodel/position/Q",
  alpha: "sim/flightmodel/position/alpha",
  lift: "sim/flightmodel/forces/fnrml_aero",
  moment: "sim/flightmodel/forces/M_aero",
  ias_kt: "sim/flightmodel/position/indicated_airspeed",
  tas_mps: "sim/flightmodel/position/true_airspeed",
  vertical_mps: "sim/flightmodel/position/local_vy",
  wind_vertical_mps: "sim/weather/aircraft/wind_now_y_msc",
  gear: "sim/flightmodel2/gear/deploy_ratio",
  flap_deg: "sim/flightmodel2/wing/flap1_deg",
  airbrakes: "sim/flightmodel2/controls/speedbrake_ratio",
};

export function frameReader(ids) {
  const state = {};
  const names = new Map(Object.entries(ids).map(([key, id]) => [String(id), key]));
  return (delta) => {
    for (const [id, value] of Object.entries(delta)) {
      const name = names.get(id);
      if (!name) continue;
      if (name === "aircraft") {
        const path = Buffer.from(value, "base64").toString("utf8").split("\0")[0];
        if (!["js3.acf", "js3_res.acf", "ask21.acf"].includes(path.replaceAll("\\", "/").split("/").pop().toLowerCase())) {
          throw new Error("Load JS3.acf, JS3_RES.acf or the stock ASK21.acf before recording.");
        }
        if (state.aircraft && path !== state.aircraft) {
          throw new Error("Aircraft changed during recording.");
        }
        state.aircraft = path;
      } else {
        const scalar = Array.isArray(value) ? (name==="ballast_kg"?value[1]+value[2]:value[0]) : value;
        if (!Number.isFinite(scalar)) throw new Error("Invalid " + name);
        state[name] = scalar;
      }
    }
    if (Object.keys(state).length === names.size) return { ...state };
  };
}

function glideSegment(samples) {
  // Keep the longest continuous interval. Never bridge pauses or relocations.
  let current = [];
  let best = [];
  for (const row of samples) {
    if (row.paused || row.replay || row.overridden || row.tow || row.on_ground ||
        row.agl_m <= 0 || row.tas_mps < 8) {
      current = [];
      continue;
    }
    const last = current.at(-1);
    if (last) {
      const dt = row.time_s - last.time_s;
      const north = (row.latitude_deg - last.latitude_deg) * 111320;
      const east = (row.longitude_deg - last.longitude_deg) * 111320 * Math.cos(row.latitude_deg * Math.PI / 180);
      if (dt <= 0 || dt > 1 || Math.hypot(north, east, row.msl_m - last.msl_m) > 12 + 150 * dt) current = [];
    }
    current.push(row);
    if (!best.length || row.time_s - current[0].time_s > best.at(-1).time_s - best[0].time_s) best = current;
  }
  return best;
}

export function summarize(samples) {
  const rows = glideSegment(samples);
  if (rows.length < 2) return { airborne_s: 0 };
  const first = rows[0];
  const last = rows.at(-1);
  const dt = last.time_s - first.time_s;
  const energy = (r) => r.msl_m + r.tas_mps ** 2 / (2 * 9.80665);
  const minmax = (field) => {
    const values = rows.map((r) => r[field]);
    return [Math.min(...values), Math.max(...values)];
  };
  return {
    airborne_s: dt,
    start_sim_s: first.time_s,
    end_sim_s: last.time_s,
    altitude_loss_m: first.msl_m - last.msl_m,
    total_energy_sink_mps: (energy(first) - energy(last)) / dt,
    mass_kg: minmax("mass_kg"),
    ias_kt: minmax("ias_kt"),
    roll_deg: minmax("roll_deg"),
    airbrakes: minmax("airbrakes"),
    gear: minmax("gear"),
    flap_deg: minmax("flap_deg"),
    wind_vertical_mps: minmax("wind_vertical_mps"),
  };
}

export async function pollFrame(datarefs, read, fetcher = fetch) {
  const entries = await Promise.all(datarefs.map(async ({ id, index }) => {
    const suffix = index === undefined ? "" : "?index=" + index;
    const response = await fetcher("http://" + server + "/datarefs/" + id + "/value" + suffix,
      { signal: AbortSignal.timeout(3000), redirect: "error" });
    if (!response.ok) throw new Error("Cannot read X-Plane dataref " + id + ": HTTP " + response.status);
    return [id, (await response.json()).data];
  }));
  return read(Object.fromEntries(entries));
}

async function capture(seconds) {
  const url = new URL("http://" + server + "/datarefs");
  for (const value of Object.values(fields)) url.searchParams.append("filter[name]", value);
  const result = await fetch(url, { signal: AbortSignal.timeout(5000), redirect: "error" });
  if (!result.ok) throw new Error("Datarefs unavailable. Load a glider in X-Plane 12.4.4 first. HTTP " + result.status);
  const { data } = await result.json();
  const ids = {};
  const datarefs = Object.entries(fields).map(([key, name]) => {
    const ref = data.find((item) => item.name === name);
    if (!Number.isSafeInteger(ref?.id)) throw new Error("Missing dataref " + name);
    ids[key] = ref.id;
    return key !== "ballast_kg" && ref.value_type.endsWith("_array") ? { id: ref.id, index: 0 } : { id: ref.id };
  });
  const read = frameReader(ids);
  const samples = [];
  let started;
  let status;
  const transport = "REST";
  try {
    let deadline;
    while (true) {
      const row = await pollFrame(datarefs, read);
      if (!started) {
        started = new Date().toISOString();
        deadline = performance.now() + seconds * 1000;
        console.log("Capturing via REST:", row.aircraft, "paused", row.paused, "MSL", row.msl_m, "m");
        console.log("Mass (kg)", row.mass_kg, "airbrakes", row.airbrakes, "bank (deg)", row.roll_deg);
      }
      samples.push(row);
      if (performance.now() >= deadline) break;
      await new Promise((resolve) => setTimeout(resolve, 200));
    }
    status = "complete";
  } catch (error) {
    status = error.cause?.message || error.message;
  }
  if (!samples.length) throw new Error(status);
  const summary = summarize(samples);
  const path = resolve(".sandbox", "glide-" + started.replaceAll(":", "-") + ".json");
  await mkdir(resolve(".sandbox"), { recursive: true });
  await writeFile(path, JSON.stringify({ started, status, transport, fields, summary, samples }) + "\n", { flag: "wx" });
  console.log(path, summary);
  if (status !== "complete" || summary.airborne_s < 10) {
    throw new Error("Incomplete capture or less than 10 continuous seconds airborne. Inspect the saved telemetry.");
  }
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const seconds = Number(process.argv[2] ?? 60);
  if (!Number.isInteger(seconds) || seconds < 10 || seconds > 600) {
    throw new Error("Usage: node aircraft/flight/record.mjs [10–600 seconds]");
  }
  capture(seconds).catch((error) => {
    console.error("Flight capture failed:", error.cause?.message || error.message);
    process.exitCode = 1;
  });
}
