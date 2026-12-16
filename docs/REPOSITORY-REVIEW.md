# Soaring Lab repository review · 16 December 2026

**Recommendation** — Make the next release about the experience of loading a glider, finding lift and understanding the result. Start with one identifiable XCSoar session. Keep standalone flight working with the desktop closed. Add a weather restore action and a lift explanation before expanding the atmospheric model.

This review covers the 0.4.2 baseline at `110b1a6` and the 0.4.3 cockpit changes. It follows the pilot's workflow across the aircraft, plugins, desktop, Python bridge, packaging and docs. Findings below are from code inspection unless marked as measured. The scenarios are proposed regression tests. No new flight data was collected for this review.

[Full panel](preview/JS3-043-panel.png) · [Electronic variometer](preview/JS3-043-vario.png) · [RES control](preview/JS3-043-encoder.png) · [Learning guide](COOKBOOK.md)

## What to keep

- Both JS3 variants share an interior. The Windows aircraft package can open its own XCSoar. The ASK 21 can use the global weather plugin and external XCSoar without modifying the stock aircraft.
- The [regional field](../src/shared/region.ts) and [plugin counterpart](../aircraft/lift/region.h) already cover off-task thermals. Free flight needs better information about those existing sources. Creating a second set of markers would make the display harder to trust.
- Separating hints, markers and assistance permits blind practice and repeatable comparisons. Keep applied lift opt-in. Preserve the installer’s staging, backup and extra-file handling.
- The [benchmark](../aircraft/flight/benchmark/report.md) records the glider, density correction, speed, time window and target. Keep the raw measurements alongside any future tuning.

## Findings in priority order

### 1. High · An exported task can miss the flight computer in view

The [aircraft launcher](../aircraft/panel/navigation.h#L100) intentionally separates JS3 device and polar settings in `AircraftData/profiles/JS3.prf`. It can reuse a map. The [planner](../src/main/planner.ts#L83) writes a task to `XCSoarData`. The [desktop mirror](../src/main/planner.ts#L13) expects the app client to be open. [Cockpit capture](../aircraft/panel/capture.h#L95) can switch to a managed desktop process after the aircraft starts. A pilot can save a task successfully and still have to find it in another profile. Starting a second client can also change which map is visible.

**Next change** — Offer “Use running XCSoar” and “Send task to this profile”. Identify the verified process, profile, aircraft, polar, last valid GPS fix, age of the last frame and source of the feed. Distinguish saved, loaded and active tasks. Keep separate profiles and ask before changing a pilot’s active route. Support local development builds.

**Acceptance** — Start aircraft first, desktop first and aircraft alone. Minimize and restore, close the app, switch JS3 → ASK 21 → JS3, and try a stale process record. Confirm the expected client, one feed for that client, correct polar and visible task in each case. A stock ASK 21 should use an external window. Never capture an unrelated window.

### 2. High · A failed weather update can disarm a working field

[setDay](../src/main/simulator.ts#L117) turns assistance, dynamics and hints off before acquiring the regional snapshot. If a read then fails, the existing field has already changed. Later failures restore regional properties but clear the toggles and leave possible partial plugin values or placement. [Stop field · keep weather](../src/renderer/src/SoaringDay.tsx#L55) accurately describes the current action. It also leaves native thermal rate at the applied value of zero.

**Next change** — Snapshot the regional settings, plugin values and placement before writing. Retain the original snapshot across preset changes. Provide separate stop and restore controls. Restore only this session’s changes, flag later user edits, read back each result, and leave force off after an uncertain recovery. If prior placement or time cannot be restored, report that explicitly.

**Acceptance** — Inject failures at snapshot, each write, placement and readback. Check original values and visible partial-recovery warnings. Try repeated day changes, a simulator restart and manual weather edits. Verify restore on both aircraft, including native thermals.

### 3. High · A lift symbol cannot explain what the aircraft is feeling

[Terrain shading](../src/shared/lift.ts#L19) uses wind, stability and terrain differences to identify candidates. The [plugin](../aircraft/lift/plugin.cpp#L517) samples the local environment and [applies bounded force](../aircraft/lift/plugin.cpp#L606) from a thermal, wave, rotor and convergence. There is no corresponding explicit ridge term in that sum. X-Plane can contribute independently. A pilot can be inside a ring with markers only, assistance inhibited, net sink, or an aged field. The vario measures total energy. It cannot identify a source on its own.

**Next change** — Add a compact “Why am I sinking?” inspection in the planner and a short status on the systems page. Separate forecast, local modeled air, actual assistance state and measured TE. Show core distance, drift, effective height band and the inhibition reason. Keep cues hidden in blind mode until debrief.

**Acceptance** — Repeat a seeded pass with markers only and assistance enabled. Include low altitude, running motor, outside-core, above-ceiling, paused and missing-data cases. The map must label estimates even when the same spot produced lift previously. Compare energy height over matched intervals.

### 4. High · Repair can install an older aircraft

[Hangar](../src/main/hangar.ts#L35) offers Repair / update for any revision mismatch. [Installation](../src/main/installation.ts#L155) stages the app’s bundled files and retains a backup. An older app can therefore replace a newer standalone installation if the pilot selects repair. This is especially relevant to pilots installing the aircraft ZIP separately.

**Next change** — Display both versions, make “Keep newer aircraft” the default and separate deliberate downgrade from repair. Test newer, older, same, unrecognized and prerelease revisions with modified textures, extra liveries, preferences and recovery after interruption.

### 5. Medium · A reposition can count as starting a task

[Planner sampling](../src/renderer/src/Planner.tsx#L89) resets the trail on a name change or a jump over 600 m. The separate task logic can interpret a jump out of the 500 m start cylinder as a valid start. Height gain uses the first inside fix even though progression waits for exit. A segment can also cross a cylinder between samples. [Task export](../src/shared/task.ts) is intended for practice.

**Next change** — Introduce a flight session boundary and a tested cylinder-crossing function. Freeze start altitude at interpolated exit. Suspend scoring across reposition, aircraft change, time reversal and stale fixes. Keep the draft route. Test a tangent, a fast crossing, overlapping zones, pause and restart.

### 6. Medium · Recording and comparison need to follow the aircraft

[Training](../src/renderer/src/Training.tsx#L57) copies accumulated rows per sample and serializes the full CSV to local storage every 15 rows during recording, up to 30,000 rows. The planner keeps polling after its first activation. [Status](../src/main/simulator.ts) reads multiple datarefs. Long-session load is a risk to measure. The [still-air estimator](../src/shared/debrief.ts#L29) uses the JS3 reference curve. Its label is useful, but the result is unsuitable as the ASK 21 baseline.

**Next change** — Share a timestamped simulator snapshot across views and record incrementally. Keep raw samples for export and simplify the visible trail. Store aircraft, mass, configuration, weather seed and assist state with each flight. Select a validated curve or omit the comparison. Replay one hour with Planner and Training open, then disconnect, reconnect and recover after a forced app exit. Compare sample count, latency and memory to a single active view.

### 7. Medium · Packaging can pass with a stale native plugin

[CI](../.github/workflows/desktop.yml#L23) builds desktop packages and runs smoke checks. The [Windows packaging script](../scripts/package.mjs#L13) builds the mirror helper. The aircraft ships plugin binaries, so successful packaging alone cannot establish that they match current C++ source. See [platform coverage](packaging.md). The Windows aircraft capabilities do not follow automatically from a macOS or Linux Electron build.

**Next change** — Gate Windows packaging on a pinned SDK, clean builds of [RES](../aircraft/res/build.cmd), [lift](../aircraft/lift/build.cmd) and [panel](../aircraft/panel/build.cmd), their tests, and an artifact manifest with source revision. Where SDK distribution requires a separate runner, record the build there. Test XCSoar startup, valid fix, task visibility, frame freshness and confirmed exit in a disposable profile. Track simulator shutdown separately from desktop smoke tests. Recheck the historical exit issue in [STATUS](../STATUS.md) before declaring it resolved.

## Flight evidence and next experiments

The [recorded still-air comparison](../aircraft/flight/benchmark/report.md) has two JS3 samples at each of three speeds. Equivalent sink differs from the XCSoar reference by −4.3% to −4.1% near 107 km/h, +1.8% to +1.9% near 131 and +4.2% to +4.4% near 154. The ASK 21 has one sample at 126.7 km/h, −5.6%. These are useful checks against a reference polar. They do not establish fidelity throughout the flight envelope.

1. Repeat at more speeds, masses and flap settings. Add banked sink, roll reversals and spoiler response. Keep wind and synthetic force off for still-air tests. Publish repeat spread and configuration with every point.
2. Reconcile the historical difference between displayed electrical power and simulator engine power before tuning launch or battery duration. Record both channels, propeller RPM, charge, temperature, climb and mast state on a common clock. Distinguish electrical input from mechanical output.
3. Run repeatable transects through a drifted thermal, lee wave and windward slope. Compare native-only, markers and assisted runs on both aircraft. Validate map-to-plugin agreement and avoid applying a second ridge contribution where native weather already supplies it.

## Feature sequence

| Order | Pilot experience | Completion test |
| --- | --- | --- |
| 1 | One XCSoar session and a “Send to cockpit” action | A task from the app opens on the JS3 computer that was already running. Close the app and keep flying. |
| 2 | Restore previous weather and inspect lift | Return to the original sky. Explain an unproductive pass using recorded state. |
| 3 | Free-flight coach | Rank off-task options by estimated arrival margin, drift and age alongside the existing nearby list. Suppress advice without terrain or polar coverage. Keep the map usable with zero task points. |
| 4 | Electronic vario modes | Add a timed average, then Netto using the active glider’s validated sink curve. Give the side keys real functions and coordinate audio with XCSoar so pilots can choose one source. |
| 5 | Review a thermal and repeat it | Compare entries, centering, net height, time and exits on a shared timeline. Replay recorded input into a development XCSoar build without sending commands to the simulator. |

Run the downgrade guard and clean native build work alongside item 1. Resolve task continuity and aircraft-specific recording before evaluating coaching results. Defer additional aircraft and larger weather claims until these comparisons are reproducible.

## Cockpit references and reuse

[B21’s ASK 21](https://xp-soaring.github.io/xplane/gliders/ASK21_B21/index.html) illustrates TE, speed-to-fly and configurable audio. The [ASG 29 development notes](https://xp-soaring.github.io/xplane/gliders/ASG29_B21/development.html) expressly allow reuse of the soaring code. That makes it a candidate for reviewing future Netto and speed-to-fly calculations. The [Air Manager S10x project](https://github.com/nan0/air-manager-instrument_lxnax-s10x) includes editable graphics. I could not establish permission to redistribute them. [LXNAV’s S8x/S10x manual](https://gliding.lxnav.com/wp-content/uploads/manuals/S8x-S10xManualEnglishRev69.pdf) is a hardware reference.

The 0.4.3 artwork and pointer geometry are original. No external aircraft mesh, firmware, dial image or third-party code from this search is bundled. The Blender previews use a sample XCSoar image. The in-simulator panel retains the live capture path. The side buttons on the round variometer remain decorative.
