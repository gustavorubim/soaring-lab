# Soaring Lab release checklist

**13 December 2026 · Windows prototype 0.1.0**  
The desktop package and both aircraft are installed on the development machine. This is a flyable development build. The nine dispatches in [PLAN.md](PLAN.md) define the scope of the first release.

## Demonstrated

- Dispatch 01. Installed the unsigned Windows application. Tested the packaged Hangar, offline ASK 21 replay, Updates panel, Flight lab navigation and engine shutdown in a disposable profile. Verified the installed aircraft files and pinned Windows runtime archives.
- Dispatch 02. Created original JS3 and JS3 RES assets, raised the wing to match the flight manual drawing and recorded the glide, electric launch and retraction. [Exterior](docs/JS3-RES-launch.png) · [Panel](docs/JS3-XCSoar.png) · [Three-view](docs/JS3-three-view.png)
- Beyond 01 and 02. Working cockpit display of the app-managed XCSoar client, local build picker, telemetry, location and weather presets, in-simulator rings and an optional practice force. [Cockpit view](docs/Thermal-cockpit.png) · [Chase view](docs/Thermal-chase.png)
- The [polar report](aircraft/flight/benchmark/report.md) includes three measured points for the revised JS3 and one stock ASK 21 point. At 153.6 km/h, normalized sink exceeded the XCSoar curve by 12.8%. The higher wing was flight tested. Flight evidence covers individual conditions and does not establish an accurate full envelope.
- [RES launch](docs/RES-launch.json) at 480 kg reached 153 m AGL in about 41 seconds under scripted stick inputs. [Retraction](docs/RES-stow.json) reached standby. Motor torque times speed gave approximately 40 kW while X-Plane's engine instrument indicated roughly 35–36 kW. The panel uses the simulator indication.
- [Release workflow](.github/workflows/desktop.yml) prepared. The Windows package was built and tested locally. The XCSoar update helper independently verified and extracted the v7.47 release into a test directory. Version 7.46.1 remains bundled.

## Next work in priority order

1. **Flight fidelity and cockpit · 07.** Repeat still-air runs in opposite headings and more flap, mass and ballast configurations. Check fast-flight drag, pitch damping, slow flight, stall recovery, bank response, tow, winch, landing and ground handling. Reconcile RES power, climb rate and endurance with reference data. Test startup using mouse and hardware, cold starts, battery faults and transitions. Complete clickable controls, sounds, liveries, pilot model, cockpit reflections and night lighting. Fly a complete circuit without the desktop app. Test aircraft changes and repeat loading on a second installation. An earlier simulator session crashed during iteration and the cause was not established.
2. **Thermal training · 06 and 08.** Measure repeated passes with assistance off and on, compare energy and frame times, exercise hiding and reset. Extend the single fixed cell to repeatable fields, drift, altitude-dependent lift and surrounding sink. The experimental forward force approximates energy and cannot reproduce a wing-level gust. Native X-Plane thermals cannot be located from these markers. Retain an unassisted mode.
3. **Flight planning and XCSoar · 04, 05 and 08.** Add routes, editable turnpoints, task synchronization, regional map management and post-flight review. Replace startup-only SIM Thermal waypoint refresh with a live integration in a development build of XCSoar. Exercise device loss, reconnects, map switches and a custom fork. Validate simultaneous Pro ATC use. The current panel mirrors the XCSoar window and input stays in that window.
4. **Install and update · 03 and 09.** Add X-Plane root discovery and reversible component installation, repair, rollback, removal and preservation of custom artwork. Exercise interrupted upgrades. The current exporter protects existing folders and the desktop installer does not update an existing aircraft folder.
5. **Platform and release checks · 09.** Connect the intended repository and run the [build matrix](docs/packaging.md). Verify native macOS and Linux desktop builds and port the Windows-only aircraft plugins. Confirm public stable release detection and rollback on a second machine. Sign and notarize release packages as applicable. Run a clean install through setup, launch, short task, landing, replay, repair and uninstall with and without network access.

## Operating the current build

See [README.md](README.md). Practice lift is opt-in. Load the aircraft first, show Markers, let X-Plane run briefly to place the cell, then launch XCSoar. After moving or hiding the cell, relaunch XCSoar to refresh the waypoint.
