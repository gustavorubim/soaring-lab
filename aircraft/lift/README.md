# SoaringLift practice display

See [soaring weather](../../docs/soaring-weather.md) for the optional time-varying field. The baseline tests below use the fixed field.

The Windows build can run in the JS3 aircraft folder or as the simulator-wide
[Global weather plugin](../../docs/COOKBOOK.md#fly-the-stock-ask-21).
The global copy owns the lift datarefs and callbacks when both are present.
It checks X-Plane's glider metadata and resets assistance on aircraft changes.
The cockpit switch and violet display below belong to the JS3 family. Training
starts off. Three integer datarefs can be set from the app.

### Cockpit check

With avionics powered, the plugin enables X-Plane's total-energy audio once.
The **VARIO AUDIO** switch above the round blue instrument toggles it.
This works with the desktop closed and with XCSoar on the centre screen.
The sound follows measured total energy, including the glider's own sink.

In an unpaused glide above 75 m AGL, with motor power below 300 W and
true airspeed from 18 to under 65 m/s, click the **clock at the bottom of
the violet instrument**. With no field it starts a regional practice field.
With existing markers it uses their positions. Click again for markers only.
The command is `soaringlab/lift/toggle`. The app's **Off** removes the field.

When the field is visible the clock shows the training state. **MARKERS**
means no practice force. **GROUND**, **MOTOR**, **LOW AGL**, **SPEED** or
**NO DATA** inhibit assistance. Once clear, click again to enable it.
**CEILING** means the thermal layer has ended. **LIFT ON** reports
**UPDRAFT**, **NEUTRAL** or **SINK** from the applied energy contribution.
An updraft can reduce sink without producing a net climb. Use the blue
TE instrument for the result. The read-only `soaringlab/lift/updraft`
reports the contribution in m/s for both fixed and dynamic fields.

| Dataref | Effect |
|---|---|
| `soaringlab/lift/visible` | Set to 1 to start a new display. Set to 0 to remove all markers and disarm assistance. |
| `soaringlab/lift/active` | Set to 1 while visible to opt in to the synthetic energy contribution. Set to 0 to keep the display and remove the contribution. |
| `soaringlab/lift/field` | Set to 1 while hidden, then turn on visibility to place a regional field. Hiding resets this switch. |

The field adds six fixed columns relative to the first point and entry track.
Seven anchors define a sample circuit. The rest of the training environment
is generated in a 160 km radius around the first point by [region.h](region.h).
The read-only double `soaringlab/lift/region_version` returns 1 when that layout
is active. The desktop [field generator](../../src/shared/region.ts) uses
the same integer hash, spacing, jitter and separation from the circuit.
Generation is limited to placements within 80 degrees of the equator and
stops at the longitude boundary. The simulator reuses nearby marker objects
within about 7 km and refreshes their positions after 200 m of movement.
The app maps all columns, including those outside this drawing distance.
The read-only double `soaringlab/lift/ceiling_m` reports the top in metres MSL.
Regional lift extends from above the 75 m AGL interlock to the higher of
300 m above placement and 1,800 m above the ground at placement, tapering
in the final 75 m. The altitude guard still disarms assistance on descent.
The single-cell trial mode remains available by leaving the field switch off.

The additional read-only coordinates are `soaringlab/lift/cell2/latitude` and
`soaringlab/lift/cell2/longitude` through `cell7`. Check both `placed` and
`field` before reading them. The map and cockpit profile use the coordinates
published by the plugin. The assistance calculation selects the strongest
eligible contribution across all columns. The aircraft-load and power
interlocks are identical to single-cell mode.

The map and flight computer can read the position of the practice cell.
Read `soaringlab/lift/placed` first. This read-only integer becomes 1 once
the scene marker is in place. While it is 1, the read-only doubles
`soaringlab/lift/latitude` and `soaringlab/lift/longitude` are the cell
centre in decimal degrees, positive north and east. The plugin calls
[XPLMLocalToWorld](https://developer.x-plane.com/sdk/XPLMLocalToWorld/)
on the local point used for the rings and the field. Hiding the display or
resetting the session clears all three values. Zero is a valid geographic
coordinate, so use the placement flag to decide when to show the marker.

In single-cell mode **cyan dashed rings** mark one generated practice cell 800 metres along the
current ground track, using heading when nearly stationary. The centre is
fixed at the altitude and local horizontal position chosen when the display
was enabled. The ring radius is 100 m. The chevrons mark the axis. Toggle
visibility off and on to place a fresh cell. It is independent of native
weather and persists until reset, even if the app closes.

**Trail diamonds** show samples from X-Plane's total-energy variometer.
Green is above +0.3 m/s, orange below −0.3 m/s and grey between them.
The plugin retains 120 samples, spaced at least 0.7 simulator seconds apart.
These measure aircraft energy, which includes the sailplane's own sink and
any applied assistance. They cannot locate unencountered natural thermals.

**Assistance is experimental.** The horizontal Gaussian has 100 m standard
deviation, a 300 m cutoff and 2 m/s peak equivalent climb. Single-cell mode tapers over
the last 75 m at each end of the marked vertical range. It approximates the
required energy by adding a forward force of `m g w / TAS`, capped at 450 N,
to the existing axial plugin force during each flight-loop callback. X-Plane
clears this shared contribution every frame. There is no direct rewrite of
position, velocity or weather. This model does not simulate a moving airmass
or wing-level gusts. Native weather remains present.

Assistance requires the matching aircraft path, display enabled, no replay,
airborne status, height over 75 m AGL, TAS from 18 to below 65 m/s and,
on the RES variant, reported engine power under 300 W. Pausing suspends the
callback's work. Replay, flight reset, a large discontinuity, user aircraft
change, disable and unload clear the active display. If the aircraft remains
loaded and unpaused, explicitly turn off assistance before closing the app.

## Rebuild and qualify

Use the Visual Studio and SDK setup from [SoaringPanel](../panel/README.md).
From the repository root, run `python aircraft/lift/assets.py` with Pillow
to build the four [instance](https://developer.x-plane.com/sdk/XPLMInstance/)
objects and their shared textures. Then run `aircraft\lift\build.cmd`. This
build tests the field equations and runs the actual callbacks against a
simulated host before compiling the x64 plugin.

## Paired flights

Two live pairs in X-Plane 12.4.4 used the 398 kg pure JS3, 0° flaps, gear up,
no native thermals and a straight pass within 3 m of the cell center.
Each capture spans about 42 simulated seconds. The table reports the change
in energy height, altitude plus true airspeed squared divided by twice gravity.

| Pair | Markers only | Practice lift | Difference | Mean sampled frame period, off / on |
| --- | ---: | ---: | ---: | ---: |
| 1 | [−25.52 m](../../docs/lift-markers.json) | [−10.42 m](../../docs/lift-assisted.json) | +15.09 m | 41.9 / 42.2 ms |
| 2 | [−25.51 m](../../docs/lift-markers-repeat.json) | [−10.46 m](../../docs/lift-assisted-repeat.json) | +15.05 m | 43.6 / 42.8 ms |

The integrated field predicts about 14.96 m in each assisted pass. Differences
use unrounded data. Sample timing, slightly different durations and changes
in drag affect the comparison. These runs do not isolate plugin overhead.
`tests/test_lift.py` checks the saved data. To record a new pair, pause in
JS3.acf and run `node scripts/lift-trial.mjs --replace-flight` with Node 24.
It replaces the current flight twice, writes both logs in `.sandbox`, pauses
and checks that assistance and markers are off.

Repeat at other speeds, bank angles, loads and frame rates. Check the
[additive force convention](https://developer.x-plane.com/article/movingtheplane/).
Confirm marker visibility by day and night, resets, RES power transitions
and coexistence with other plugins. No live test is implied by the build.
