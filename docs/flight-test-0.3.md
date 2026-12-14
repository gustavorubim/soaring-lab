# JS3 flight test card · 0.3.0

Windows x64 · X-Plane 12.4.4 · simulation only

## A short first flight

1. **Start with Soaring Lab closed.** Choose the unpowered JS3 in X-Plane. Start airborne in daylight with instrument power on. Check that the central display shows Flight. With the simulator paused, confirm the pause annunciation. Resume and watch the trail build.
2. **Check the glider.** Confirm flight controls, gear, trim, flap and spoiler positions. For an airborne start above 75 m AGL, the top centre bezel can set neutral glide once. Use the bottom left button for Systems. With equal water in both wing stations, start and stop the dump. Total weight and water should fall together. Try a gentle turn and watch the wingtips in an external view.
3. **Record.** Toggle **Plugins → JS3 flight computer → Start / stop flight recording**. Fly a few circles. Stop the recording and find the CSV under `%LOCALAPPDATA%\SoaringLab\Flights`.
4. **Try XCSoar.** Choose **Open XCSoar** in that menu. Review the first-run notice yourself. Keep the window open, unminimized and in flight mode. With X-Plane running, confirm that the map position moves, compare altitude and return to Flight with the bottom left button. Exit XCSoar before switching to the desktop-managed client.
5. **Try the RES.** Use [the simulator launch exercise](COOKBOOK.md#launch-the-js3-res). Check that switching to Systems shows the battery estimate. Watch the mast deploy before advancing power. Confirm it stows after the idle and retract commands.
6. **Practise in a changing sky.** In the optional app, start the unpowered JS3 airborne at Adelaide. Apply **Coastal front** in Flight lab, resume the simulator, then choose **Practice lift**. In Planner, find the dashed teal line and nearby thermals. Compare Explore and Blind. Stop the field and reset regional weather in X-Plane afterwards.
7. **Review.** Open the CSV in Training, export a copy, scrub the timeline and compare a second flight from the same air start. If no log is available, **Try example** opens the recorded Coastal front pass. [Illustrated steps](COOKBOOK.md#record-and-compare-flights).

## Observed in this build

| Exercise | Observation |
| --- | --- |
| Standalone JS3 glide with no desktop process | Water dropped from 50.0 to 45.9 kg. Mass dropped from 448.0 to 443.9 kg. Both reported CG offsets stayed at zero. |
| Three more airborne starts | 36 readings across 0 and 158 kg in the JS3 and 55 kg in the RES. Both stations matched and longitudinal offset stayed at zero. |
| RES runway start with engine running | Scripted stick inputs, 159 m AGL after 42 s, about 94% charge remaining. Full retraction and Standby after the next 13 s. |
| Modified Club day, 4 kt from 190°, 3.2 m/s selected | Modelled lift ranged from −0.49 to +1.88 m/s. Hidden cues left assistance active. Peak roll contribution was 99 N·m. |
| Coastal front | Peak front contribution 1.45 m/s, combined modelled air motion up to 2.51 m/s. The plugin returned 23 surface samples. These values describe the field, not net aircraft climb. |
| Standalone GPS transmitter | An independent loopback receiver verified three changing frames each of GGA, RMC and LXWP0 with checksums. The standalone XCSoar map still needs a pilot's first-run check. |
| Packaging | All 52 aircraft files matched across the ZIP, packaged files and local installation. The packaged app exercised install, repair, remove, restore, terrain views, example playback and engine shutdown. |

The simulator API drove the automated tests. Flight controls and onboard instruments run inside X-Plane. A clean-machine trial, tow, full circuits, landings, extended polar measurements, thermal calibration and independent assessment of cockpit and handling fidelity remain open. The weather approximations have not been benchmarked against Condor.

For a useful report, include the variant, airfield, loading, launch type, weather file, assistance setting and first unexpected behaviour. Review logs and screenshots for personal information before sharing.
