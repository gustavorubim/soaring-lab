# Soaring Lab release checklist

**16 December 2026 · 0.4.3 cockpit**

[Repository findings and next features](docs/REPOSITORY-REVIEW.md) · [Panel render](docs/preview/JS3-043-panel.png)

Both variants have continuous TE and heading pointers, flush variometer digits, labeled computer keys and revised bezels. The RES display shows a single battery gauge. Local checks covered the exported geometry, 72 automated tests and the native motor, lift and lifecycle harnesses. The new panel still needs an in-simulator day and night check, including view angles, pointer movement, powered-off screens and click targets. Earlier flight results below retain their original version and date.

## Historical flight and release notes

**14 December 2026 · Windows prototype 0.3.1**
The desktop package and both aircraft are installed on the development machine. This is a flyable development build. The nine dispatches in [PLAN.md](PLAN.md) define the scope of the first release.

## 0.3.1 RES panel

The [new motor controls](docs/COOKBOOK.md#launch-the-js3-res) include a separate mast toggle, an animated power encoder and a simulation-specific AXIS/DIAL selector. The [JS3 RES technical brochure](https://storage.e.jimdo.com/file/071e13c3-ff95-4c4e-b9d1-50fa3aeeac2d/JS3%20RES%20TECHNICAL%20BROCHURE_2023.pdf#page=6) describes a rotary power control. We show requested power in 5% steps and read actual RPM from the simulator.

## 0.3.0 flight tests

[Start with the test card](docs/flight-test-0.3.md) or [use the illustrated cookbook](docs/COOKBOOK.md).

1. **Standalone.** Native Flight and Systems pages, the CSV recorder and optional aircraft-hosted XCSoar work independently of Electron. The aircraft opened and mirrored the bundled program. A separate receiver verified the changing GPS and LX stream. The standalone first-run notice still needs pilot review before confirming GPS on the XCSoar map.
2. **Airframe.** Balanced wing ballast with a working drain, load-dependent visual wing flex, pre-stall sound and an estimated battery temperature with power limiting. Short airborne checks covered both variants. A scripted 480 kg RES launch reached 159 m AGL in 42 seconds and retracted to Standby.
3. **Weather.** Added local slope and shadow sampling, a water check, rotor disturbance and an adjustable moving convergence band. The Coastal front exercise reached 1.45 m/s of modelled convergence near Adelaide. This is a simulator measurement.
4. **Training.** Cockpit and desktop recording, CSV review, flight comparison, three challenges and still-air speed estimates. Packaged playback used [the actual Coastal front pass](src/shared/coastal.csv), starting after the initial airspeed transient.

## Demonstrated

- Dispatch 01. Installed the unsigned Windows application. Tested the packaged Hangar, offline ASK 21 replay, Updates panel, Flight lab navigation and engine shutdown in a disposable profile. Verified the installed aircraft files and pinned Windows runtime archives.
- Dispatch 02. Created original JS3 and JS3 RES assets, raised the wing to match the flight manual drawing and recorded the glide, electric launch and retraction. [Exterior](docs/JS3-RES-launch.png) · [Panel](docs/JS3-XCSoar.png) · [Three-view](docs/JS3-three-view.png)
- Beyond 01 and 02. Working cockpit display of the app-managed XCSoar client, local build picker, telemetry, location and weather presets, in-simulator rings and an optional practice force. [Cockpit view](docs/Thermal-cockpit.png) · [Chase view](docs/Thermal-chase.png)
- The [polar report](aircraft/flight/benchmark/report.md) includes six reciprocal measurements for the revised JS3 and one stock ASK 21 point. The previous 12.8% excess sink near 154 km/h fell to 4.2–4.4% in the two new passes at that speed. The higher wing was flight tested. Flight evidence covers individual conditions and does not establish an accurate full envelope.
- [RES launch](docs/RES-launch.json) at 480 kg reached 153 m AGL in about 41 seconds under scripted stick inputs. [Retraction](docs/RES-stow.json) reached standby. Motor torque times speed gave approximately 40 kW while X-Plane's engine instrument indicated roughly 35–36 kW. The panel uses the simulator indication.
- The public [desktop workflow](https://github.com/gustavorubim/soaring-lab/actions/workflows/desktop.yml) builds and tests Windows, macOS and Linux packages. Hangar supports a CPU fallback when WebGL is unavailable. The XCSoar update helper independently verified and extracted the v7.47 release into a test directory. Version 7.46.1 remains bundled.
- Dispatch 03. Hangar discovers simulator folders, checks file digests, stages installation and repair, and offers reversible removal and restoration. Tests cover multiple roots, custom files, edited textures, corrupt bundles, unrelated folders, junctions and recovery after an interrupted rename.
- Dispatch 06. [Two pairs of JS3 passes](aircraft/lift/README.md#paired-flights) gained 15.09 and 15.05 m of energy height relative to markers alone. Each pass ended paused with markers and force off. This test covers one speed, mass and heading.

## Next work in priority order

**First release check · [Fly both gliders with only the aircraft ZIP](PLAN.md#standalone-release-check).** The live display and autonomous recorder were checked with the desktop closed. Repeat on a clean machine, fly a tow and complete both circuits before release.

1. **Flight fidelity and cockpit · 07.** Extend reciprocal still-air runs to more flap, mass and ballast configurations. Check fast-flight drag, pitch damping, slow flight, stall recovery, bank response, tow, winch, landing and ground handling. Reconcile RES power, climb rate and endurance with reference data. Test startup using mouse and hardware, cold starts, battery faults and transitions. Refine clickable controls, the synthesized sound mix, liveries, pilot model, cockpit reflections and night lighting. Fly a complete circuit without the desktop app. Test aircraft changes and repeat loading on a second installation. An earlier simulator session crashed during iteration and the cause was not established.
2. **Thermal training · 06 and 08.** The [soaring day controls](docs/soaring-weather.md) add drift, heating, sink, wind bands, roll cues and experimental lee waves to the regional field. Repeat paired flights at other speeds, bank angles and loads. Isolate frame cost with the plugin disabled. Validate the wave model over multiple ridges and validate terrain-dependent convection and add cloud placement. The experimental forward force approximates energy and cannot reproduce a wing-level gust. Native X-Plane thermals cannot be located from these markers.
3. **Flight planning and XCSoar · 04, 05 and 08.** Planner now offers two regional maps, editable routes, distance and bearing, cylinder tracking, task export and a Windows mirror. Validate imported tasks and full circuits in XCSoar, then add two-way synchronization, task scoring and live waypoint refresh. Exercise device loss, reconnects, map switches and a custom fork. Validate simultaneous Pro ATC use. Input stays in the XCSoar window.
4. **Install and update · 03 and 09.** Qualify the new installation dialogs on a second simulator installation. The desktop installer updates the app. Use Hangar to update the aircraft and plugins together. Individual plugin updates and automatic cleanup of old backups remain open.
5. **Platform and release checks · 09.** Test desktop builds on physical Macs and Linux systems and port the Windows-only aircraft plugins. Confirm public stable release detection and rollback on a second machine. Sign and notarize release packages as applicable. Run a clean install through setup, launch, short task, landing, replay, repair and uninstall with and without network access.

## Stability

During 0.2.0 testing, X-Plane 12.4.4 exited after the Aosta flight with Windows exception `0xc0000374`. After restart the corrected JS3 passed [four ballast checks](docs/glides/ballast.ndjson) and an [Aosta repeat](docs/glides/aosta.ndjson). The cause of the exit is unresolved. Keep this build classified as experimental until repeat loading, pausing and aircraft changes have been tested on another system.

## Operating the current build

See [README.md](README.md). Practice lift is opt-in. Load the aircraft first, show Markers, let X-Plane run briefly to place the cell, then launch XCSoar. After moving or hiding the cell, relaunch XCSoar to refresh the waypoint.
