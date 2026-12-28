# Soaring Lab

[![CI](https://github.com/gustavorubim/soaring-lab/actions/workflows/desktop.yml/badge.svg)](https://github.com/gustavorubim/soaring-lab/actions/workflows/desktop.yml)

**Fly the 18 m JS3 in X-Plane 12.** Launch under electric power, stow the propeller and follow the lift with XCSoar in the cockpit.

**Already flying the stock ASK 21?** [Install Global weather](docs/COOKBOOK.md#fly-the-stock-ask-21) to use the same practice sky, regional planner and live XCSoar feed with X-Plane gliders on Windows. The ASK 21 uses XCSoar in a separate window or the Planner mirror.

**[Open the illustrated cookbook](docs/COOKBOOK.md)** · [Install both gliders](docs/COOKBOOK.md#install-and-verify-both-gliders) · [Try free flight](docs/COOKBOOK.md#find-lift-in-free-flight) · [Build a task](docs/COOKBOOK.md#build-a-task) · [Learn XCSoar](docs/COOKBOOK.md#connect-xcsoar) · [Troubleshoot](docs/COOKBOOK.md#verification-and-troubleshooting)

[![JS3 RES climbing away from Adelaide with the electric motor extended in X-Plane 12](docs/preview/JS3-RES-launch.webp)](docs/JS3-RES-launch.png)

[**Get started**](#start-here) · [**Test an XCSoar build**](#flight-computer-and-local-development) · [**Flight data**](aircraft/flight/benchmark/report.md) · [**Builds**](https://github.com/gustavorubim/soaring-lab/actions/workflows/desktop.yml) · [**Roadmap**](STATUS.md) · [**Condor comparison**](docs/condor-gap-analysis.md)

| In the cockpit | Finding the core |
| --- | --- |
| [![The live XCSoar moving map on the JS3 center display above Adelaide](docs/RES-cockpit-02.png)](docs/RES-cockpit-02.png) | [![A JS3 approaching cyan practice rings in chase view](docs/preview/Thermal-chase.webp)](docs/Thermal-chase.png) |
| Run the bundled XCSoar or bring your own build. The center screen mirrors the live flight computer. | Spot the cyan rings from the air. Fly through with markers alone, then repeat with practice lift enabled. |
| **Hangar** | **Flight lab** |
| [![The electric JS3 in the interactive desktop hangar](docs/preview/hangar.webp)](docs/hangar.png) | [![Flight lab showing the glider track and the practice core on a local map](docs/preview/lab.webp)](docs/lab.png) |
| Inspect the pure glider and electric RES from any angle. [See the three-view drawing](docs/JS3-three-view.png). | Set the starting point and weather, then track your distance to the same practice cell you see in X-Plane. |

**Development preview** · Captured in X-Plane 12.4.4 and the Soaring Lab desktop app. Select a screenshot for the full-resolution view. The full simulator integration currently requires Windows x64. See the [platform guide](docs/packaging.md) for macOS and Linux. This independent project is for simulation only and has no manufacturer endorsement.

[Repository review and next features](docs/REPOSITORY-REVIEW.md)

## Inspect the RES cockpit

In **Hangar → RES · Self-launch → Cockpit**, choose **Master close-up**. Drag to inspect the instrument panel and scroll to zoom. The red guard and toggle move together in the simulator. [See how the cockpit is built](aircraft/cockpit/README.md).

| Master guard and pivot | Pilot's instrument panel |
| --- | --- |
| [![The folded red guard, wound spring and toggle mounts](docs/preview/JS3-master-guard.png)](docs/preview/JS3-master-guard.png) | [![RES instrument panel with the master raised and a sample XCSoar map](docs/preview/JS3-043-panel.png)](docs/preview/JS3-043-panel.png) |

| Electronic variometer | Motor and battery display |
| --- | --- |
| [![Continuous TE pointer and flush display](docs/preview/JS3-043-vario.png)](docs/preview/JS3-043-vario.png) | [![Single HV indication, RPM, power and encoder](docs/preview/JS3-043-encoder.png)](docs/preview/JS3-043-encoder.png) |

[Inspect the PAGE and XCSOAR keys](docs/preview/JS3-043-keys.png). These Blender renders use the exported aircraft mesh, studio lighting and sample instrument readings. [See the interactive Hangar view](docs/preview/JS3-master-hangar.png).

## Fly a changing sky

[**Configure a soaring day**](docs/soaring-weather.md) in Flight lab. Follow a moving core in Planner, feel the sink at its edge, then switch to **Blind** and try to centre using the variometer. The five presets change X-Plane weather. Simulated lift and roll require **Practice lift**.

[![Wind, clouds, thermal cycle and training hints in Flight lab](docs/soaring-weather.png)](docs/soaring-weather.png)

The [six reciprocal glide runs](aircraft/flight/benchmark/report.md) at 398 kg now fall within 4.4% of the XCSoar reference at the three speeds tested. This preview still needs validation at other weights and flap settings. See [open issues](STATUS.md) before flying.

## Fly without a task

[![Free flight around Gawler with the five nearest thermals listed by bearing and distance](docs/preview/free-flight.webp)](docs/free-flight.png)

Open **Planner → Free flight** with the JS3 loaded. Choose **Markers** and unpause briefly. The map follows the glider. The badge counts practice thermals within 10 km and the sidebar lists the five nearest. Select one for a bearing line, then click the core again to inspect its rings. Zoom out to see the rest of the field. The crosshair resumes following after you pan.

The training field extends 160 km from the first core. Every teal location belongs to Soaring Lab’s simulated environment. X-Plane’s native thermal centres are unknown. **Assist** adds experimental energy inside these columns when eligible. **Markers** alone leaves the flight model unchanged.

| [![Bearing to an off-circuit thermal](docs/preview/inspect-lift.webp)](docs/inspect-lift.png) | [![Ridge and wave potential in the Aosta valley with a preview wind](docs/preview/wave-preview.webp)](docs/wave-preview.png) |
| --- | --- |
| Inspect a diversion without adding a turnpoint. | Preview ridge and wave potential with a hypothetical wind. |

## Plan a practice flight

[![A seven-core task surrounded by additional thermals and the JS3 on the regional map north of Adelaide](docs/preview/planner.webp)](docs/planner.png)

1. Open **Planner → Task** and choose Adelaide or Aosta. Drag to pan, scroll to zoom around the pointer, or follow the glider with the crosshair. The app reads the local [XCSoar regional map](https://www.xcsoar.org/download/maps/) and displays roads, waterways and town names. Select **Get map** to download the selected file once. The grid works offline without it. Map data includes [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). This is a simulator training display without terrain clearance or airspace guidance.
2. For a first exercise, choose **Try a triangle from air start**. Alternatively, load a JS3 in Flight lab, choose **Place regional field** in Planner and briefly unpause. **Practice loop** draws a closed circuit through seven cores. The surrounding thermals stay available. Switch to **Free flight** to hide the route and suspend tracking while keeping your draft. The teal markers identify the practice field. The green and amber trail records observed total energy. **Assist** is a separate, experimental energy input.
3. Use **Add points** to click up to ten locations. Rename or reorder them, then select **Close circuit** to return to the first point. Each region keeps one draft. **Track task** watches for entry and exit at the start and entry at subsequent 500 m cylinders. The app shows distance, true bearing and the change in altitude at the finish. This practice tracker uses sampled positions and does not implement contest scoring.
4. **Save to XCSoar** writes a separate racing task in the managed simulator profile. Load the new `.tsk` file from XCSoar’s task manager. This never replaces the active task. Moving or hiding training cores does not move saved turnpoints. Rebuild a route if you want to follow the new field.
5. On Windows, open XCSoar through Soaring Lab and select **XCSoar mirror** to view that client beside the map. Keep XCSoar unminimized and use its own window for input. The mirror stops when you leave the view. It reads only the managed XCSoar client, using the same window checks as the cockpit.

### Read the lift layers

Open **Planner → Lift layers** to show or hide each overlay. These switches affect only the map. **Training lift** controls the simulator markers and optional assistance separately.

| Layer | What the map shows |
| --- | --- |
| Teal thermals | All placed Soaring Lab training cells. The solid circle has a 100 m radius. The dashed circle marks the 300 m cutoff. Click a cell outside point editing to see the bearing. Click again to zoom in. At regional zoom the centres appear as dots. |
| Orange task | The planned course and its 500 m cylinders. A shared start and finish has both point numbers. |
| Blue ridge potential | Windward slopes highlighted using local map elevation and the simulator wind at the aircraft. |
| Purple wave potential | A broad search area downwind of prominent crests in strong, stable flow. The shading cannot resolve wave phase or confirm rising air. |
| Green and amber trail | Recorded total-energy climb and sink, including any assistance applied. |

Select **Preview** to vary wind direction, speed and stability on the map without changing X-Plane. Select **Simulator** to return to measured weather. The terrain layers require a supported XCSoar regional map. They do not identify native thermal cores or inject lift into X-Plane. See [how the estimates work](docs/lift-layers.md).

## Start here

1. Download the `desktop-windows-2022` artifact from a successful [desktop workflow](https://github.com/gustavorubim/soaring-lab/actions/workflows/desktop.yml) while signed in to GitHub, or [build locally](docs/packaging.md). Extract and run `Soaring-Lab-0.4.3-x64-Setup.exe`. This unsigned build includes Electron, Python, XCSoar, both aircraft and the Windows aircraft plugins.
2. Close X-Plane. In **Hangar → Install & manage**, choose the X-Plane 12 root folder and confirm **Install**. Both aircraft go in `Aircraft/Soaring Lab/JS3`. Opening the same menu again verifies the files.
3. Start X-Plane and open **Flight lab**. Choose Adelaide, few clouds, thermals off and a runway for the RES or an airborne start for the pure glider. Confirm the flight replacement. Aosta requires local scenery. The connection uses X-Plane's local Web API v3 on port 8086.
4. Choose **Panel view** for a closer look at the instruments. **Forward view** restores the normal view. The [flight guide](aircraft/flight/README.md) lists the available flap, wheel, trim, speedbrake and release controls. Hardware assignments remain yours.

### Keep your paint and preferences

For a Windows aircraft-only installation, extract `SoaringLab-JS3-0.4.3.zip` into an empty `Aircraft/Soaring Lab` folder. The aircraft can fly without the desktop app. The centre display has live flight and systems pages. Use **Plugins → JS3 flight computer** to open the bundled XCSoar or record a flight. [Standalone instructions](docs/COOKBOOK.md#fly-without-the-desktop).

[**Review your own flight**](docs/COOKBOOK.md#record-and-compare-flights) in Training. Import a cockpit CSV, replay your circles, compare two tracks and explore how the MacCready setting changes cruise speed.

[![Training in Soaring Lab with a coastal convergence exercise](docs/training.png)](docs/training.png)

After updating the desktop app, use **Install & manage → Repair / update** to apply aircraft changes. The app verifies the staged files before switching folders. It carries over additional files such as liveries and preferences. Edits to bundled files, including repainted default textures, stay in the previous folder under `Output/Soaring Lab/backups`.

**Remove** moves the entire aircraft into that backup folder. **Restore latest** brings back the last saved folder, including its preferences, and saves the current one if present. Close X-Plane before making changes. **Export copy** is available for a separate copy in an empty location.

## Electric self-launch in the simulation

With JS3 RES selected, use an engines-running runway start and keep the throttle at idle. Click the red guard for **RES master**. Wait for the self-test to reach STANDBY. To fly with the panel dial, click **AXIS** beside the knob after self-test. Check for **DIAL** and **0%**. Click the orange **EXT / RET** toggle above the power display immediately left of XCSoar. At READY, scroll over the knob or click its left or right side. The pointer and percentage show requested power and the screen shows measured RPM and kW. Return to 0% to retract. To use the hardware throttle again, set both controls to idle and click **DIAL**. Flight lab offers the same master and mast commands. X-Plane bindings are `soaringlab/res/master` and `soaringlab/res/pylon`.

For the scripted test we used 480 kg, the fifth flap setting, stowed spoilers and wheel brake released. At idle, command retraction and wait for STANDBY before switching off. The simulator must be unpaused for the mechanism to move. The mast takes about six simulated seconds each way plus blade indexing time.

The [manufacturer's RES description](https://jonker-sailplanes.com/propulsion-systems/) and [JS-MD 3 RES manual, section 8](https://www.manualslib.com/manual/3365319/Jonker-Sailplanes-Js3-Res.html) informed the simulator controls. The prototype combines two packs into one 7.4 kWh bank. The small display rounds charge to 5%, RPM to hundreds and indicated motor power to whole kW. The self-test is timed. Separate 12 V feeds, contactor faults, charging, heat, limits and the full DCU menu are outside this prototype. It does not simulate a real-world operating checklist.

## Flight computer and local development

The JS3 opens XCSoar automatically after three seconds of avionics power on Windows. To use a desktop task or development build, launch the managed client before loading the JS3. Review the first-run notice, then keep the XCSoar window open behind X-Plane. The cockpit shows a read-only live mirror. To restore it, choose **Plugins → JS3 flight computer → Open XCSoar**. See [SoaringPanel](aircraft/panel/README.md).

The bridge reads position, UTC, track, ground speed, pressure altitude, TAS and total energy from X-Plane and sends GGA, RMC and LXWP0 via a loopback TCP connection to the managed LX profile. It stops advancing position while paused. Use the isolated profile in `%LOCALAPPDATA%/SoaringLab/XCSoarData`. Maps for Adelaide and the Alps are local test data. New installs can choose regional files using XCSoar. Changing flight regions does not switch map files.

To test a fork, close the XCSoar window and choose **Flight lab → Run local build**. Select a trusted local Windows build named `XCSoar.exe` with its dependencies alongside it. Each selection is for that launch. The next standard launch uses the bundled build. The packaged `resources/xcsoar` includes the corresponding source archive, license and authors. The [vendoring notes](vendor/xcsoar/README.txt) record its origin. The app uses the simulator profile for both builds. Back it up before testing profile migrations.

## Lift experiments

With the default fixed field, the weather selector sets native X-Plane thermal strength when loading a flight. **Markers** adds cyan rings for nearby practice columns, including the first one 800 m ahead, plus a trail of measured total-energy climb (green), sink (amber) and near-neutral segments (gray). It cannot locate native thermal cores. **Practice lift** also applies a bounded forward force equivalent to a maximum of 2 m/s of energy gain at the center. It is an experimental energy approximation. It does not reproduce a vertical gust or roll effects. Keep it off for performance testing. The [lift source](aircraft/lift) includes the engagement conditions and tests.

Turn markers on and unpause briefly to place the cell. Flight lab plots the first core and your track on a north-up local map. Planner shows the entire field. To display the seven circuit anchors in XCSoar, open XCSoar after placement and zoom in to 10 km or closer. SIM Thermal waypoints are a snapshot. Close and reopen XCSoar after moving or hiding the field. In X-Plane, nearby trail samples are delayed to keep the chase camera clear.

[![Cyan training rings seen through the JS3 canopy in X-Plane](docs/preview/Thermal-cockpit.webp)](docs/Thermal-cockpit.png)

In [two paired simulator trials](aircraft/lift/README.md#paired-flights), the JS3 retained about **15 m more total energy** in each assisted pass than it did with markers alone. Both passes still lost energy overall.

## Updates

Open the circular arrows button in the header to check stable public releases. Local builds default to `gustavorubim/soaring-lab`. GitHub builds check their own repository. CI artifacts do not appear as stable releases. A newer Soaring Lab release links to the release page for manual installation. XCSoar uses a separate version check. On Windows, close the managed XCSoar window, choose **Upgrade** and confirm to stage the official 64-bit portable ZIP in the app data directory. The helper verifies its SHA-256 against GitHub's release metadata before extracting. Reopen XCSoar for the change to take effect. **Restore bundled** returns to the pinned version. Existing profile settings can differ between versions.

## Reproduction

Use Windows, Node 24 and Python 3.12 or later. Install dependencies with `npm ci`. Use `npm run check` and `npm run pack` to verify the aircraft, build the app, hash-check the runtime downloads and create the NSIS installer. Use `npm run dev` for development after packaging the vendor files once. The development app uses Python from PATH.

```powershell
npm run smoke -- "dist/win-unpacked/Soaring Lab.exe"
python scripts/verify-release.py dist/win-unpacked/resources "C:/X-Plane 12/Aircraft/Soaring Lab/JS3"
node aircraft/flight/record.mjs 60
```

The smoke test uses a disposable profile to check hangar, cockpit, Flight lab, offline ASK 21 replay and process shutdown. The recorder only reads data. The scripts `scripts/test-flight.mjs`, `scripts/lift-trial.mjs` and `scripts/res-trial.mjs` are manual lab tools that replace the current flight or move simulator controls. The latter applies temporary stick inputs for a repeatable launch and releases control on completion.

See [exterior](aircraft/exterior/README.md), [cockpit](aircraft/cockpit/README.md), [model](aircraft/flight/README.md) and [benchmark](aircraft/flight/benchmark/report.md). Regenerate the RES control surface with `python aircraft/res/display.py` after changing the main panel. This needs Pillow and the local Windows Consolas Bold font. Native plugin builds require the X-Plane SDK and MSVC 2022. Set XPSDK to the SDK root and use each plugin's build.cmd. The compiled plugins are included in the aircraft tree.

## Licensing and contributing

See [licensing and attribution](docs/licensing.md) for existing third-party notices and the current licensing review. [Contributing](CONTRIBUTING.md) explains build and test expectations.

## What remains

The synthetic airfoils and photo-based cockpit are approximations. Several buttons are decorative. The real JS3 RES's exact fuselage length, battery electronics, propulsion drag, climb performance, sound, lighting at night, broader speed and ballast curves, stalls, towing, landing and VR require further development. Flight lab supplies a small set of starts and weather options. See [the plan](PLAN.md) for reversible component updates, task synchronization and later features.
