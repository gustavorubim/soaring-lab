# Flying a changing sky

**Soaring Lab 0.4.0 · Windows x64 · X-Plane 12.4.4**
[Illustrated exercise](COOKBOOK.md#fly-a-changing-sky) · [Flight tests](../aircraft/flight/benchmark/report.md) · [Open issues](../STATUS.md)

![Flight lab weather settings](soaring-weather.png)

## First flight

For the stock ASK 21, follow [the global weather exercise](COOKBOOK.md#fly-the-stock-ask-21). The global plugin checks X-Plane's glider flag. The JS3's local copy defers to the global plugin, so only one instance applies lift. Without the global plugin the JS3 keeps its local weather support.

Update both aircraft in Hangar. In Flight lab load the unpowered JS3 airborne over Adelaide, with zero water. Allow X-Plane to finish loading. Under **Soaring weather → Configure** choose **Club day → Explore → Apply to X-Plane**. Resume the simulator. Open **Planner → Free flight** and look for the first core ahead of you. You can inspect nearby alternatives without setting a route.

Choose **Assist** in Planner or **Practice lift** in Flight lab to add the generated lift, sink and roll. Try a straight pass first. Compare the change in total energy with the applied value in the weather panel. On the next pass try **Blind** and use the variometer to find the lift. You can restore **Explore** during the turn. **Coach** uses 90 seconds of elapsed field time, so choosing it late can hide the markers immediately.

![A changing field over Adelaide with 37 cores within 10 km and an alternative selected to the north](soaring-map.png)

| Starting point | Wind aloft | Cloud base MSL | Exercise |
| --- | ---: | ---: | --- |
| Club day | 8 kt from 270° | 2,700 m | Find the surrounding sink, then the strongest part of the climb. |
| Blue thermals | 5 kt from 155° | 2,550 m | Practise without cumulus cues. Coach hides the cores after 90 seconds. |
| Cloud streets | 17 kt from 315° | 3,200 m | Compare stronger and weaker bands along the wind. Native clouds can be offset. |
| Coastal front | 12 kt from 245° | 2,800 m | Track the dashed teal band in Planner and try flying along it. |
| Alpine wind | 24 kt from 285° | 3,900 m | Try Aosta with terrain layers on. Change wind direction across a ridge. Watch the wave reading. |

The base uses metres **above sea level**. At or above that altitude thermal lift disappears. Set the base above the aircraft and terrain for this exercise. To repeat an exercise, start from the same point and heading, time of day, weather settings and seed. The seed controls variation between cores. Wind direction, height, sunshine and time still affect each pass.

**Weather changes persist.** Applying a day selects manual regional weather, sets wind, turbulence and cloud layers, disables native thermals and replaces the previous practice field. It switches assistance off. Allow the clouds time to change. **Stop field · keep weather** removes the training field. Reload the desired weather in X-Plane to return to live conditions. The normal flight setup can also load a fresh preset. Avoid combining this mode with other weather writers.

## What the readings mean

- **Slope heating** blends local terrain orientation, shadow samples, water and cloud-base clearance into the strength of nearby cores. Remote sources outside the probe area use the regional model.
- **Convergence** sets the strength of a moving, wind-normal lift band at the first anchor. The exercise approximates a front. It does not detect coastlines. **Save weather** exports the selected settings and seed. **Load weather** stages a file for review before applying it.
- **Heating** scales thermal strength with solar elevation. A dark sky can produce an empty thermal map. **Cycle** controls the average lifetime of each pulse. Cores grow, drift, fade and re-form. Strength varies across wind-aligned bands and changes with altitude. The radius on the map changes from one core to the next.
- **Wave** estimates vertical speed downwind of a crest. The plugin samples a 13 km upwind terrain section at 500 m intervals. It needs a local wind of at least 10 m/s, a temperature decrease under 8 °C/km and an adequately prominent ridge. A zero reading is normal in many valleys. The [ridge and wave map](lift-layers.md) shows potential across terrain. It cannot guarantee a climb.
- **Applied** measures the energy added or removed by the plugin, converted to m/s. The variometer also responds to the aircraft's own sink, manoeuvres and native weather. A positive contribution can coexist with a descending glider.
- **Roll** is the additional moment calculated from lift sampled on opposite sides of the wing. The force is bounded between −320 and +650 N and roll between −350 and +350 N·m. Practice assistance disengages on the ground, at or below 75 m AGL, outside 18 to under 65 m/s true airspeed or with motor power at or above 300 W. Re-enable it deliberately once the conditions allow.
- **XCSoar** keeps receiving live telemetry and the cockpit continues to mirror the managed client. Moving thermal centres are excluded from new static waypoint exports. Restart the managed client to clear any old practice waypoints. A route already imported into XCSoar remains fixed.

## Cockpit and sound

![Electric JS3 with XCSoar in the climb](RES-cockpit-02.png)

The [controller close-up](https://www.youtube.com/watch?v=cHpverMxn6M&t=175s) informed the guard, green charge bars and controller placement. The [actuator sequence](https://www.youtube.com/watch?v=cHpverMxn6M&t=274s), [flap grip and sill](https://www.youtube.com/watch?v=cHpverMxn6M&t=525s) and [powered climb](https://www.youtube.com/watch?v=cHpverMxn6M&t=808s) guided the detailing and synthesized sound layers. The [audio source](../aircraft/res/audio.h) generates its own samples and routes them through [X-Plane's sound API](https://developer.x-plane.com/sdk/XPLMPlayPCMOnBus/). No footage or audio was extracted into the aircraft. The cockpit retains XCSoar in the centre. Both green indicators currently reflect one 7.4 kWh bank. Independent pack temperatures, faults, the full controller interface and measured sound levels remain open.

## Evidence and boundaries

The [XP-Gliding project](https://github.com/jlgabriel/xp-gliding) inspired day settings, drift and thermal lifetimes. The [C++ field](../aircraft/lift/atmosphere.h) and [TypeScript map](../src/shared/sky.ts) are independent implementations written for Soaring Lab. The app writes [X-Plane regional weather](https://developer.x-plane.com/article/weather-datarefs-in-x-plane-12/). The wave approximation uses the general wind, stability and terrain relationships described by the [National Weather Service](https://www.weather.gov/mrx/mountainwaves).

- In the [Adelaide test](glides/adelaide.csv), a modified Club day used 4 kt from 190° and 3.2 m/s core strength. The simulated contribution ranged from −0.52 to +2.55 m/s. The largest absolute roll contribution was 43.2 N·m. Switching to Blind removed the map target while assistance continued. [Repeat the live test](../scripts/weather-trial.mjs) only in a disposable flight. Run `node scripts/test-flight.mjs load 0 33 1.5` then `node scripts/weather-trial.mjs` with Node 24. These commands replace the flight and weather.
- The [glide results](../aircraft/flight/benchmark/report.md) compare six clean intervals at 398 kg against a quadratic fit through XCSoar reference points. The tests cover one mass and a neutral flap setting. They predate the change to the **empty** second payload station. The launcher and [ballast check](../scripts/ballast-trial.mjs) now use a balanced payload station for water. Run `node scripts/ballast-trial.mjs YPAD JS3` to replace the flight and exercise three loadings.
- In [four Adelaide launches](glides/ballast.ndjson), all 48 samples recorded zero longitudinal CG offset, stowed spoilers and neutral flap. The unpowered JS3 carried 0, 50 and 158 kg of ballast. The RES carried 55 kg. Each run covered only the first seconds of flight.
- On the [Aosta repeat](glides/aosta.ndjson) at 448 kg, the Alpine preset with wind changed to 32 kt from 012° gave 14.42–14.45 m/s of local wind. The simulated lee contribution ranged from −0.28 to −0.01 m/s. Combined thermal and wave energy reached +0.77 m/s. These readings confirm that the code responded to terrain and weather. They do not establish the accuracy of the predicted wave. X-Plane reported missing custom terrain files in this region.
- The model uses bounded energy and roll inputs. X-Plane still computes flight dynamics and native terrain flow. Individual cumulus clouds do not track the generated cores. Convergence, slope heating and rotor are approximations. Full three-dimensional convection and measured agreement with Condor remain open. This prototype is for simulation only.
