# Planner lift overlays

The descriptions below cover fixed training cores. With a [soaring day](soaring-weather.md) active, the app computes the changing field at your altitude and hides the cores when the hint timer expires.

Use these layers for simulation exercises only. SoaringLift publishes the circuit coordinates, regional layout version and thermal ceiling. The app reconstructs the identical regional field independently of any route. Older plugins show just the positions they supply. A marker remains visible for orientation at low zoom. All distance rings use the same local scale as the task geometry. Markers can be visible with assistance off.

## Free flight

Choose **Markers** in Planner and briefly unpause. A 160 km field surrounds the first core. The map follows the aircraft until you pan, zoom with the wheel or select a core. Select the crosshair to resume following. Regional zoom uses dots, closer views show the core and edge. The sidebar ranks the closest five within 10 km by horizontal distance and gives true bearings. These distances do not imply glide reachability. A local grid works outside the two supported regional maps.

Switching between **Free flight** and **Task** leaves the simulator field and saved task intact. Free flight suspends local task tracking. Selecting a thermal only adds a bearing line unless you are editing points. **Recenter regional field** moves the simulator field and switches assistance off. The previous task stays fixed geographically. The managed XCSoar waypoint file captures only the seven circuit anchors at launch.

The field simulates practice locations. The app has no catalogue of native X-Plane thermal positions. Only **Assist** adds energy in practice columns, subject to the [plugin limits](../aircraft/lift/README.md). The elevation and wind overlays never control that assistance.

## Terrain estimates

Soaring Lab reads the elevation raster and geographic transform from the checksum-verified XCSoar region file. It decodes signed 16-bit elevations locally with OpenJPEG. Shaded relief remains visible in calm weather. The grid has 0.0025° spacing, so narrow features can be missing.

Simulator mode samples the wind at the aircraft and the regional temperature profile every seven seconds. It applies one wind to the displayed region. The measured vertical air speed in the layer panel is a single reading at the aircraft. It cannot establish the cause or extent of lift.

The following cutoffs are simulation heuristics and have no operational significance.

- Ridge shading requires at least 3 m/s of wind. The renderer compares the terrain about 700 m upwind and downwind. It highlights rises greater than 50 m across that interval.
- Wave shading requires at least 10 m/s of wind and a temperature decrease smaller than 8 °C/km in the layer bracketing the aircraft. It screens for crests with at least 240 m of relief on both sides along the wind direction over 2.4 km. Eligible areas are shaded about 2–8 km downwind. The shading ends at higher intervening terrain. Missing stability data suppresses this layer.
- These areas show where to investigate in the simulator. A shaded area can include sink. Actual wave formation depends on the vertical structure and orientation of the flow. See the [National Weather Service explanation of mountain waves](https://www.weather.gov/mrx/mountainwaves).

**Preview** substitutes a hypothetical wind and stability setting, initially from 270° at about 25 kt with stable air. The amber control identifies preview mode. It never sends weather or force commands. The route, aircraft, measured trail and placed thermal locations still use their original inputs.

## Checks

Run `node --test tests/lift-overlay.test.mjs` to verify the scale, calm and missing weather, reversed winds and stability filtering. With both regional maps installed, `node scripts/smoke.mjs --packaged --check-terrain` exercises the packaged terrain decoder and writes map views into `build/review`. The two maps are local data and are excluded from the app packages.
