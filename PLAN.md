# Soaring Lab for X-Plane 12

**Implementation plan · 13 December 2026**

The **Jonker JS3 Rapture** and **JS3 RES** must fly directly from X-Plane's aircraft chooser with only the aircraft package installed. No desktop app, background service, XCSoar installation, network connection or X-Plane Web API is required for normal flying. Aircraft plugins ship inside the aircraft folder. The optional Electron companion adds managed installation, XCSoar development tools, weather controls, training overlays, task planning and review.

## Standalone release check

1. Extract the aircraft ZIP on a clean installation. Leave the companion and XCSoar uninstalled. Select each glider in X-Plane and verify the flight instruments, trim, spoilers, flaps, gear and audio. Test a fresh airborne start and a reload using X-Plane alone. Preserve pilot inputs and saved flight states.
2. Fly a tow and release in the JS3, then an electric self-launch and mast retraction in the RES. Complete a circuit and landing in each with native X-Plane weather.
3. Verify that the centre display provides useful live information on its own. Make a lost data source obvious and avoid frozen readings. Repeat with the companion connected, closed in flight and reconnected. Check for uninterrupted flight controls, instruments and propulsion throughout.

## The flight that proves the product

1. Run one Windows setup program. Open **Hangar**, confirm the detected X-Plane folder and install the JS3 and Soaring Lab plugin. See versions and a separate readiness check for each component.
2. Choose **Aosta · Find the core**. The map shows LIMW, a local practice area and a return goal. Choose the 18 m JS3, light loading, an airborne practice start, a saved weather preset and **Training**. A briefing lists which settings will be applied and which need confirmation in X-Plane.
3. Click **Open XCSoar**. The bundled program opens beside X-Plane with the simulation profile, JS3 polar and practice task. It follows the aircraft. No separate XCSoar installation, manual IP entry or developer tools.
4. Load the JS3 in X-Plane. The app checks the actual aircraft and location. Start the exercise. Find a drifting thermal using a translucent column, a core marker and the cockpit vario. See the same thermal on the desktop map. Turn guidance off with a joystick binding while circling. Lift and instrument readings continue unchanged.
5. Finish the exercise. Scrub through the flight and see where the aircraft circled relative to the drifting core. Select **Fly again → Realistic**. Repeat the same generated conditions with the visual aids hidden. Compare time to establish a climb, height gained and average climb over the same interval.

This is the first integrated demo. A tow departure, a short triangle task and a complete landing are required for release. The longer Alpine expedition comes after the short exercise works.

## Decisions and evidence

| Decision | Basis and consequence |
|---|---|
| Windows x64 first, targeting the installed X-Plane 12.4.4 build | Local inspection found X-Plane 12.4.4-r2, Plane Maker, Airfoil Maker, the stock ASK 21, LIMW and the Aosta scenery tile. Use this installation for later live checks. Keep paths configurable and discover other installations. |
| Start with the unpowered 18 m JS3 | [EASA A.616, section B](https://www.easa.europa.eu/en/downloads/22592/en#page=10) distinguishes the JS-MD 3 sailplane, its jet option and the separate RES model. The 18 m version gives us a defined target for geometry and performance. Design interchangeable tips now. Defer 15 m and powered variants. |
| Mirror the Pro ATC installation experience | The local Pro ATC project uses Electron, React, TypeScript, electron-vite, electron-builder, NSIS, a managed Python process and a vendored uv binary. Follow that structure with independent app IDs, ports, settings, installer and updates. Assess its simulator bridge, terrain map, startup and diagnostic code for reusable pieces. Keep both apps usable together. |
| Ship actual XCSoar | The [Windows portable release](https://www.xcsoar.org/download/) and its [JS-3 polar entries](https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/Polar/PolarStore.cpp#L154-L155) cover both spans. Start qualification with 7.46.1 x64. Make the flight computer useful immediately and avoid duplicating route planning in the cockpit. |
| Use X-Plane for aircraft dynamics | Read normal flight data with the [local Web API](https://developer.x-plane.com/article/x-plane-web-api/). Use a small native XPLM plugin for in-world objects and flight-loop work. The aircraft must remain flyable in native weather with the companion closed. |
| Separate native observations from generated lift | Laminar describes [localized thermals and ridge lift](https://developer.x-plane.com/article/x-plane-12-flight-model-report/). Its [weather query](https://developer.x-plane.com/sdk/XPLMGetWeatherAtLocation/) and [weather record](https://developer.x-plane.com/sdk/XPLMWeatherInfo_t/) expose samples including a thermal climb rate. I found no documented catalog of native core locations, radii or lifetimes. Test the samples before relying on them. |

**Scope of this review.** These findings come from local files, source and documentation. No simulator flight, aircraft export, XCSoar connection or plugin test has run yet. The product name, initial variant, platform order and release targets are proposed defaults.

## What the pilot sees

Use a persistent status strip for **Simulator · Aircraft · Lift plugin · XCSoar · Recording**. Each item opens a specific fix, such as choosing an installation, reloading the aircraft or reconnecting the computer. The primary button reflects the next meaningful action. Keep setup usable with the simulator closed.

| View | Main actions |
|---|---|
| **Hangar** | Preview the actual JS3 model, inspect installed versions, install, verify, repair, roll back or remove individual components. Select livery, pilot mass, water load and preferred units. |
| **Plan flight** | Pick a mission or free flight. Search airports, place ordered turnpoints and sectors, choose tow, winch or practice start where supported, set time and weather, save a preset and preview distance. Show missing scenery or map coverage. |
| **Lift & weather** | Choose Native or Generated, set strength, radius, density, ceiling, wind, drift and seed where supported. Preview a cross-section and map. Control each layer, opacity, labels, visibility distance, assistance level and cockpit shortcut. |
| **Fly** | Offer a full terrain map and a compact Pro ATC-style strip for a second monitor. Show task leg, altitude, airspeed, total-energy vario, estimated netto, climb history and connection age. Open or refocus XCSoar. Keep controls for hide-all, stop generated lift and end flight distinct. |
| **Debrief** | Synchronize the map, altitude and energy plots with replay time. Select a circle or leg, compare attempts and export a simulator-marked track. Show missing samples and uncertainty. |

Provide a local terrain and airport map using data from the selected X-Plane installation where available. XCSoar needs its own compatible map files. Offer an Aosta map with verified redistribution terms or a guided, cached download/import during setup. Show a clear map-free fallback with task geometry. Never silently apply real-world pilot settings, upload simulation tracks or enable internet tracking.

## How the pieces fit

| Component | Responsibility |
|---|---|
| Electron main process and isolated React renderer | Desktop UI, installation manifests, update checks, child process supervision, diagnostics and narrow access to local files. |
| Local Python engine | Discover datarefs over REST and stream them over WebSocket. Normalize units, plan tasks, prepare scenarios, record flights, serve the desktop map, drive XCSoar and compute debrief metrics. Bundle the locked runtime dependencies for an offline core install. |
| Native C++ XPLM plugin | Run a bounded, nonblocking flight-loop callback, evaluate the active field at simulator time, publish nearby cells and samples, place markers and apply only validated effects. Keep networking, disk operations and heavy terrain work off the simulator thread. Keep XPLM calls on that thread. |
| JS3 aircraft package | Own the Plane Maker flight model, cockpit, manipulators, objects, materials, audio and liveries. Keep essential flight controls and instruments independent of Electron and the training plugin. |
| Vendored XCSoar executable | Run as a separate desktop window. Accept simulated instruments via a local TCP connection. Load its own profile, aircraft, map and task files. |

**One authoritative field.** Put the deterministic thermal evaluator in a small portable library shared by the plugin and an offline test/replay tool. Python supplies a versioned scenario with explicit cell parameters and weather inputs. During flight the plugin publishes time-stamped field snapshots for the map and recorder. Avoid a second renderer-specific model. Include scenario version, seed, start state, terrain reference, wind, simulation clock and parameter hash in each recording. Capture changing inputs when repeating a seed alone would give different results.

**Connection rules.** Use loopback by default and a session token for control messages. Negotiate protocol versions and capability flags before arming the plugin. Resolve simulator dataref IDs on every reconnect. Log timestamps, units and validity. Distinguish indicated and true airspeed, pressure and GPS altitude, MSL and AGL, total-energy climb and inferred airmass motion. Freeze on pause, split tracks at teleports and stop effects on replay, aircraft change, disconnect or stale control heartbeat. Resume only after the current session is verified.

**Installation rules.** Detect installations and let the pilot choose one. Stage checksummed packages, show the file changes, wait for X-Plane to exit, then install into dedicated folders such as `Aircraft/Soaring Lab/JS3` and `Resources/plugins/SoaringLab`. Track ownership and prior versions. Recover from interrupted updates, preserve changed liveries and profiles, and remove only owned files. Never overwrite stock aircraft, shared plugins, Pro ATC or existing XCSoar data. Test in a disposable directory before a live installation.

## Aircraft production

| Work package | Deliverable and review |
|---|---|
| Reference and dimensions | Build a source ledger with variant, drawing or photograph rights, measurement, confidence and unresolved details. Check 18.00 m span, 9.95 m² area and 6.86 m length against [EASA section B](https://www.easa.europa.eu/en/downloads/22592/en#page=11). Obtain or derive defensible airfoil and mass approximations and label them. Separate visual measurements from aerodynamic inputs. |
| Flyable prototype | Create a new XP12 `.acf` and airfoils. Establish wing and tail geometry, inertia, CG, control travel, trim, flaperons, airbrakes, retractable wheel, tow release, water loading and dump. First fly the simple shape in calm air with all assistance off. |
| Exterior | Author editable Blender sources for the fuselage, wing sections, winglets, tail, canopy, gear, wheel doors, controls, vents and fittings. Add wing flex, control animations, transparent canopy, reflections, normal maps, distance detail levels and original paint schemes. Export OBJ8 via [XPlane2Blender](https://developer.x-plane.com/tools/blender/). |
| Cockpit | Build the seat, harness, stick, pedals, release, flap and brake levers, trim, ballast and gear controls, readable placards, yaw string and correct pilot viewpoint. Provide clickable controls with matching commands, working airspeed, altimeter, total-energy vario with audio, compass and a compact original task display. Check legibility and interaction from the seated view. |
| Sound and finishing | Create original airflow, slip, airbrake, gear, canopy, switch, rolling and vario sounds. Include aircraft selection icons, preview renders, a paint kit, controller mapping guide, quick start and a reproducible source-to-package build. Check asset rights and branding before publication. |
| Flight validation | In still air measure stabilized sink across speed, flap and loading combinations. Compare with independent published curves when available. Check handling, stall progression, slip, tow, release, water dump, approach and rollout. Retest with the finished assets. Document residual differences and get pilot feedback before claiming fidelity. |

**First quantitative check.** At the [XCSoar 18 m reference mass of 398 kg](https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/Polar/PolarStore.cpp#L155), the preliminary comparison points are 0.55, 0.72 and 1.12 m/s of sink at 100, 130 and 160 km/h respectively. Target agreement within 10% at those points under matched reference conditions. Record density, speed convention, configuration, measured mass and uncertainty. These are regression targets for a simulator. A matching three-point curve alone cannot validate the handling.

## Vendored XCSoar

1. Pin the portable archive and matching source revision in a vendor manifest with URL, SHA-256, build provenance, license text and notices. Include the verified executable and runtime files in the installer. Package corresponding source and build instructions for distribution and review all third-party data separately. Keep local patches isolated and reproducible. See [upstream source and license](https://github.com/XCSoar/XCSoar/tree/v7.46.1).
2. Create a dedicated writable simulation data folder. Verify [the pinned launch options](https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/CommandLine.cpp) for `-datapath`, `-profile` and `-fly` on Windows. Use external-device mode so the X-Plane stream drives motion. Disable live tracking. Test on a machine with an existing real-flight profile and verify it stays unchanged.
3. Start a loopback TCP server in the engine. Preconfigure [XCSoar as a TCP client](https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/Device/Config.hpp). Begin with checksummed GGA and RMC for GPS position, time, MSL altitude, track and groundspeed. Add [LXWP0](https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/Device/Driver/LX/Parser.cpp) only after validating TAS, pressure altitude, total-energy vario and wind against the actual driver. Leave unavailable fields blank. Verify stale-data behavior, pause, reconnect and time acceleration.
4. Generate the JS3 profile, CUP waypoints and [XCSoar task file](https://xcsoar.readthedocs.io/en/latest/task_file.html) from the same flight definition as Electron. Check sector geometry, start and finish rules, pilot mass and ballast. Compare the active leg on both screens during a short task. Show separately whether the process is running, a device is connected and data is fresh.
5. Later, offer an explicitly enabled LAN output for a pilot's own tablet. Keep local use fully functional without a tablet, account or cloud service.

## Lift, visualization and replay

Atmosphere and visual assistance are independent controls. Changing a display option must never change the aircraft's energy.

| Mode | What changes the flight | What can be shown |
|---|---|---|
| **Native** | X-Plane weather only. The plugin contributes zero forces. | Measured track, energy history, wind and clearly marked estimates of encountered lift or terrain-favored slopes. Never present an inferred core as known. |
| **Generated** | A controlled baseline plus specifically enabled, calibrated model effects. Begin with one isolated thermal in calm air over flat terrain. | Known model geometry and strength, with separately measured glider response. Native terrain and residual weather effects remain distinguishable. |

| Assistance | Map and in-world behavior |
|---|---|
| Training | Draw drifting columns with a core, radius, strength and surrounding sink. Use rings or sparse markers if transparency is unreadable. Allow layer-by-layer control. |
| Assisted | Show broad likely lift zones, fading at short range. Suppress exact centers, strengths and timers. |
| Realistic | Hide training markers and all privileged field data on every live display. Retain ordinary cockpit cues, XCSoar and measured history. |
| Debrief | Reveal the recorded field for generated sessions, including core drift. Keep native sessions limited to observations and labeled estimates. |

**Physics qualification.** Compare the existing Glider Soaring RL thermal, wind and task modules with [Allen's updraft model](https://ntrs.nasa.gov/citations/20060004052) and [XP-Gliding](https://github.com/jlgabriel/xp-gliding). Use them as benchmarks and check provenance before reusing code. Retain X-Plane aircraft dynamics. Start with a known radial profile, height taper, drift, finite lifetime and compensating sink. Validate a marker-only pass first using [XPLM instances](https://developer.x-plane.com/sdk/XPLMInstance/).

Then run paired passes with the same initial conditions and visual guidance off. Characterize native lift first. Verify a quiet baseline or flag mixed conditions and disable scored comparisons. Test [additive forces and moments](https://developer.x-plane.com/article/movingtheplane/) as an approximation to moving air. Never write aircraft position or velocity to simulate lift. Compare the change in total-energy height per second against the sampled updraft along each path. Check roll response at the edge, entry and exit transients, dry and ballasted weights, banks and 30/60/120 fps. Proposed target for a steady uniform test cell is mean energy-rate error within 0.2 m/s and variation across frame rates within 0.1 m/s. If the model fails, keep it experimental and ship only verified modes until corrected.

**Replay and coaching.** Store the observed track, task events, control inputs, model samples and visibility changes. Report time to first sustained climb, average climb, height per circle and leg speed. Show core offset only when the field is known. Compare matching sessions with different assistance settings. Add a previous-flight ghost before considering an RL pilot. Do not score pilots against lift the system could not observe.

## Dispatch order

Each row is a bounded assignment. Close it with changed files, repeatable checks, actual evidence and remaining limitations. A recorded test does not count as a live simulator pass.

Build and version this product in its own repository. The developer's other simulator projects serve as design references only. The build and installed product must work independently.

| ID | Assignment | Depends on | Evidence required to close |
|---|---|---|---|
| 01 | Define scenario, telemetry and package formats. Establish the Electron shell, managed engine, recorded-flight fixture, build command and Windows installer skeleton. | — | Install in a clean test profile, replay one flight offline and stop without orphan processes. |
| 02 | Start the original JS3. Produce the reference ledger, dimensioned three-view, editable exterior blockout and first loadable Plane Maker model. | Start alongside 01 | Scale checks, cockpit and exterior screenshots and a recorded unassisted glide. No stock or downloaded aircraft substitutions. |
| 03 | Build Hangar, component verification and the reversible aircraft/plugin installer. | 01 | Test interrupted update, rollback, modified livery, multiple roots and removal in a fake X-Plane tree. Repeat with the prototype when available. |
| 04 | Implement the live Web API bridge, recorder and compact Fly view. | 01 | Use the installed ASK 21 as a control. Test reconnect, sim pause, discontinuities, missing data and simultaneous Pro ATC operation. |
| 05 | Vendor and launch XCSoar, deliver the simulated instrument stream and synchronized practice task. | 01 for replay, 04 for live | Compare recorded and live values on the real XCSoar display. Demonstrate profile isolation, map setup, task activation and recovery after restart. |
| 06 | Build the native plugin, single-cell field, markers and energy experiments. | 01 for field tests, 04 for live | Publish paired-pass results on the ASK 21, frame-time cost, hide-all test and failure behavior. Leave JS3 effects disabled pending qualification in 08. |
| 07 | Finish the JS3 exterior, working cockpit, systems, sounds, liveries and performance tuning. | 02 | Pass the aircraft checks above, produce a versioned package and fly a complete circuit with the companion closed. |
| 08 | Build Plan flight and Lift & weather, integrate Aosta, saved presets, setup verification, assistance modes and basic debrief. | 02–06 | Repeat 04 and 06 on the prototype JS3 before enabling effects. Demonstrate the opening flight twice with the same generated field. Include a native flight with no false core markers. |
| 09 | Qualify the full installer and first release. | 07, 08 | Recheck lift on the final aircraft. On a clean Windows profile install, fly a tow and a short task, land, review, update, repair and uninstall. Verify offline restart, existing settings and X-Plane logs. Deliver installer, checksums, notices, source assets, guide and test report. |

**Start with 01 and 02 together.** The first review should show an installable app playing a reference flight alongside an original, flyable JS3 prototype. Track the airframe and app independently so a delay in one does not hide the status of the other. The two highest-risk experiments are aircraft fidelity and realistic energy transfer from generated lift. Do them before investing in a large mission library.

**After the first release**, prioritize terrain-aware ridge visualization and mountain-wave experiments, then mission packs, 15 m tips, optional propulsion, tablet pairing, more advanced cockpit displays, Mac and Linux packaging, ghost flights and coaching from the existing RL research. Give each new lift type the same measurement and replay tests as thermals.
