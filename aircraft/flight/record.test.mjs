import { test } from "node:test";
import assert from "node:assert/strict";
import { frameReader, pollFrame, summarize } from "./record.mjs";

test("decode X-Plane values without mutating earlier samples", () => {
  const read = frameReader({ aircraft: 10, time_s: 20, gear: 30 });
  const path = "Aircraft\\Soaring Lab\\JS3\\JS3.acf";
  const encode = (s) => Buffer.from(s + "\0").toString("base64");
  assert.equal(read({ 10: encode(path), 20: 5 }), undefined);
  const first = read({ 30: [1] });
  const second = read({ 20: 6, 30: [0] });
  assert.deepEqual(first, { aircraft: path, time_s: 5, gear: 1 });
  assert.equal(second.gear, 0);
  assert.throws(() => read({ 10: encode("elsewhere.acf") }), /Load/);
  assert.throws(() => read({ 30: [] }), /Invalid/);
});

test("accept the stock ASK 21 and prevent mixing airframes in one log", () => {
  const read = frameReader({ aircraft: 1 });
  const path = "Aircraft/Laminar Research/Schleicher ASK 21/ASK21.acf";
  assert.equal(read({ 1: Buffer.from(path).toString("base64") }).aircraft, path);
  assert.throws(() => read({ 1: Buffer.from("JS3.acf").toString("base64") }), /changed/);
});

test("poll by GET only and select the first gear element", async () => {
  const refs = [{ id: 101 }, { id: 202, index: 0 }];
  const read = frameReader({ time_s: 101, gear: 202 });
  const seen = [];
  const sample = await pollFrame(refs, read, async (url, options) => {
    assert.equal(options.method ?? "GET", "GET");
    assert.equal(options.redirect, "error");
    seen.push(url);
    return Response.json({ data: url.endsWith("index=0") ? [1] : 35.2 });
  });
  assert.deepEqual(seen, [
    "http://127.0.0.1:8086/api/v3/datarefs/101/value",
    "http://127.0.0.1:8086/api/v3/datarefs/202/value?index=0",
  ]);
  assert.deepEqual(sample, { time_s: 35.2, gear: 1 });
  await assert.rejects(pollFrame(refs, read, async () => new Response(null, { status: 404 })), /HTTP 404/);
});

function straight(t) {
  return {
    time_s: t, tas_mps: 30, agl_m: 1200, msl_m: 1800 - .7 * t,
    latitude_deg: 45, longitude_deg: 7, gear: 0, airbrakes: 0, ias_kt: 57,
    wind_vertical_mps: 0, roll_deg: 0, flap_deg: 0, mass_kg: 398,
  };
}

test("measure the longest valid interval, breaking on tow, ground, pause or teleport", () => {
  const data = Array.from({ length: 50 }, (_, i) => straight(i));
  data[12].tow = 1;
  data[29].paused = 1;
  data[33].latitude_deg = 47;
  data[39].on_ground = 1;
  const result = summarize(data);
  assert.equal(result.start_sim_s, 13);
  assert.equal(result.end_sim_s, 28);
  assert.equal(result.airborne_s, 15);
  assert.ok(Math.abs(result.total_energy_sink_mps - .7) < .001);
  assert.equal(summarize(data.map((r) => ({ ...r, replay: 1 }))).airborne_s, 0);
  assert.equal(summarize(data.map((r) => ({ ...r, overridden: 1 }))).airborne_s, 0);
});

test("exchange speed for height at constant total energy", () => {
  const begin = straight(0);
  const end = { ...straight(1), tas_mps: 29 };
  end.msl_m = begin.msl_m + (30 ** 2 - 29 ** 2) / (2 * 9.80665);
  const result = summarize([begin, end]);
  assert.ok(Math.abs(result.total_energy_sink_mps) < .001);
  assert.ok(result.altitude_loss_m < 0);
});
