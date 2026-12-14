# JS3 Rapture 18 m · Flight prototype

The [aircraft folder](../JS3) contains the unpowered `JS3.acf` and electric `JS3_RES.acf`. They share airfoils, the base exterior and the 3D cockpit. The flight model runs inside X-Plane 12. Keep the bundled aircraft plugin in place for instrument and RES behavior.

This is a simulation prototype. It has no manufacturer endorsement. Use these numbers only for evaluating the add-on.

## Initial simulator setup

1. With X-Plane closed, place the complete JS3 folder under `Aircraft/Soaring Lab/JS3` in a test installation. Keep the `Airfoils` and `objects` folders next to `JS3.acf`.
2. Select **Jonker JS3 Rapture 18 m** in the glider category. For the design comparison, use a total simulated mass of 398 kg with no water, 80 kg at the pilot station and the default CG. Check the actual mass after loading.
3. Start in a calm, clear manual-weather preset with thermal activity disabled and no other lift plugins. Use an airborne start or an X-Plane tow and release. For the still-air regression select the third flap position, retract the main wheel and stow the airbrakes.
4. Check that the instruments move and the control directions match the exterior animations. The initial cockpit eye is centred at 1.54 m behind the nose, 0.38 m above the datum. If the view looks wrong after an aircraft switch, reset the 3D cockpit view.

The following command IDs are available in the local X-Plane 12.4.4 `Resources/plugins/Commands.txt`.

| Action | Suggested command |
|---|---|
| Disconnect tow or winch | `sim/flight_controls/glider_all_release` |
| Change flap setting | `sim/flight_controls/flaps_up` and `sim/flight_controls/flaps_down` |
| Extend or stow airbrakes | Speedbrake axis or `sim/flight_controls/speed_brakes_toggle` |
| Toggle main wheel | `sim/flight_controls/landing_gear_toggle` |
| Open or close canopy | `sim/flight_controls/canopy_toggle` |
| Toggle total-energy audio | `sim/systems/total_energy_audio_toggle` |

## References and estimates

| Input | Basis | Treatment |
|---|---|---|
| Geometry | [EASA.A.616 issue 06, section B, pp. 11–13](https://www.easa.europa.eu/en/downloads/22592/en#page=11) | 18 m span, 9.95 m² projected wing, 6.86 m length. The projected polygon is adjusted by less than 1 mm in chord at 3 m. Blade-element sampling introduces a further small numerical error. |
| Limits | Same type certificate, unpowered JS-MD 3 | 600 kg maximum mass, 270–398 mm CG behind the root leading edge, six flap positions, principal speed references. The ACF uses a single structural envelope and two flap speed thresholds. It does not reproduce the complete load schedule. |
| Geometry detail | Soaring Lab exterior and cockpit design | Approximate four segments per half-wing, winglet, washout, T-tail, control sizes, tow positions, sprung wheel geometry and 20 fuselage cross-sections. The moving surfaces use X-Plane wing indices 0–3 for flaps, 4–5 for ailerons, 8–9 for elevators and 10 for rudder. Indices 6–7 model the fixed winglets. |
| Raised shoulder wing | [JS-MD 3 AFM, figure 1.6-2](https://storage.e.jimdo.com/file/fa3a988a-c54b-4a62-be5d-4b57360bc96c/JS-MD%25203%2520Aircraft%2520Flight%2520Manual.pdf#page=15) | The updated model places the root at 0.408 m, winglet tip at 1.55 m and horizontal stabilizer at 1.42 m above the nose datum. The traced sweep moves the area-weighted quarter chord approximately 47 mm aft. The 1.82° effective tail incidence is a first-order moment correction. These dimensions are estimates from the three-view. |
| Loading | Prototype assumptions | Empty equivalent 318 kg, compensated pilot station at CG, 158 kg capacity at a second, balanced payload station, 300 mm default CG behind the root leading edge. The station simplifies pilot trim weights and wing tank balance. The RES has 55 kg capacity. These are fixed loads for the duration of the flight. A jettisonable load moved the CG 0.27 m forward in X-Plane 12.4.4 at 50 kg, so in-flight dumping is disabled. |
| Aerodynamics | Original synthetic `SL-13` and `SL-10` sections | Smooth analytical coefficients over ±180°, one Reynolds block per foil, normalized thickness profiles, flap angles −4/−2/0/4/8/16°, differential ailerons with flap coupling. All aerodynamic, gear and control parameters remain subject to flight testing. No proprietary airfoil, geometry or texture files were imported. |
| Initial performance comparison | [XCSoar 7.46.1 polar store, JS-3 18 m](https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/Polar/PolarStore.cpp#L155) | Compare the design at 398 kg with 0.55, 0.72 and 1.12 m/s sink at 100, 130 and 160 km/h respectively. |

## Electric variant

Select **Jonker JS3 RES 18 m** to evaluate the powered variant. The model uses a native electric drive at 40 kW and 4,350 rpm with a two-blade 1.2 m propeller. X-Plane computes thrust and electrical consumption. Animated mast deployment and propeller visuals use the aircraft plugin. An invisible fixed thrust station and X-Plane's folding propeller option approximate the change in drag. The thrust line and mass distribution do not move through the mast's deployment arc.

The [RES type certificate, section C](https://www.easa.europa.eu/en/downloads/22592/en#page=17) gives the power, operating limits and two-pack launch mass of 575 kg. The [manufacturer's data](https://jonker-sailplanes.com/js3-rapture/) and [technical brochure](https://storage.e.jimdo.com/file/071e13c3-ff95-4c4e-b9d1-50fa3aeeac2d/JS3%20RES%20TECHNICAL%20BROCHURE_2023.pdf#page=6) inform the 400 kg equipment-inclusive empty mass and modeled 7.4 kWh usable energy. The two packs are combined into a single equivalent 384 V bank. The surrogate blade twist, airfoil, 92% efficiency and charge curve are estimates. For comparison with the brochure's two-pack example, configure 480 kg total mass.

This prototype shares the 6.86 m base fuselage. The RES type sheet lists 6.94 m overall. Tail geometry, loading changes, motor cooling, energy use and climb behavior need further qualification. The unpowered JS3 reference polar does not validate the RES model.

## Rebuild and verify

Run in the repository root. The model builder uses only the Python standard library. The exported files can be reproduced without reading an existing aircraft. Change `build.py` when iterating on the design so a rebuild preserves the change.

```powershell
python aircraft/flight/build.py
python aircraft/flight/build.py --check
python aircraft/flight/build.py --reference
python aircraft/flight/test_model.py
python aircraft/flight/test_polar.py
node --test aircraft/flight/record.test.mjs
```

The optional `--reference` command writes only `.sandbox/reference/JS3.acf`, reconstructing the original lower-wing configuration used for the first recorded glide. It does not change the current package. The model tests parse the exported files independently, check geometry, wing attachments, mass, controls, object references and the airfoil angle tables, then estimate still-air sink from profile drag, projected body area, tail drag and induced drag. The calculation assumes a span efficiency of 0.94, standard sea-level density, small glide angle and an untrimmed clean wing. Its ±10% threshold is an engineering regression only. It cannot establish X-Plane compatibility, handling or measured performance.

## Record a live glide

With the aircraft loaded, run the following from the repository root using Node 24.

```powershell
node aircraft/flight/record.mjs 60
```

The optional duration is 10–600 wall-clock seconds. The tool reads the [local Web API v3](https://developer.x-plane.com/article/x-plane-web-api/) on loopback port 8086, resolves fresh dataref IDs and polls the values with concurrent HTTP GET requests. It waits 200 ms between polls. Individual values in a sample may come from adjacent simulator frames. It sends no flight or control commands. Each run writes a new `.sandbox/glide-*.json` with the dataref dictionary, samples and a summary. The summary excludes ground, tow, paused, replay and position-override samples. It splits discontinuous tracks and reports the longest airborne interval by simulator time. Check tow status, mass, wind, flap position, speed, bank and gear before interpreting the result. A ten-second airborne interval is a capture check only.

For each reference speed, collect at least 30 seconds of stabilized straight flight with matching mass and density, then repeat in the opposite direction. Compare total-energy height loss per second with the reference sink. Record the simulator build, weather, active plugins, flap selection, loading, screenshots and any aircraft-related warnings from `Log.txt`. Check pitch trim, bank response, slow flight, tow-release behavior, landing and rollout separately. Do not classify a test as passed until the relevant simulator evidence is available.

## Benchmark against the stock ASK 21

The [comparison report](benchmark/report.md) separates measured glide results from design estimates. Reproduce it with the command below. The script opens the local ASK 21 ACF and associated airfoils read-only. Only hashes and derived figures enter the report. No simulator connection is used.

```powershell
python aircraft/flight/polar.py --xplane "C:\X-Plane 12"
```

For additional speed points, record one 45–60 second segment per speed with `record.mjs`. Pass the JSON file paths together after `--xplane` and its path. Use `--output .sandbox/polar` for scratch comparisons. The parser accepts the unpowered JS3 and stock ASK 21 for scoring. The ASK 21 has a fixed wheel. The RES can be recorded but is excluded from unpowered glide comparisons. Each file contributes at most one point. Current measurements cover the revised JS3 near 107, 130 and 154 km/h and the ASK 21 near 127 km/h. The [six accepted JS3 runs](../../docs/glides) use headings 098° and 278° at 398 kg. Other speeds, flap settings and masses remain to be tested.
