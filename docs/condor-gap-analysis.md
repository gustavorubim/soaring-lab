# What Soaring Lab can learn from Condor 3

**13 December 2026** · [Cookbook](COOKBOOK.md) · [Project status](../STATUS.md) · [JS3 measurements](../aircraft/flight/benchmark/report.md)

This comparison describes the 0.1.0 baseline. See the [0.2.0 test notes](soaring-weather.md) for implemented weather controls, drift, roll cues and hidden markers.

**The first exercise I would build is a free flight near Gawler.** Find a climb with all the help on, fly the same conditions again with the rings hidden, then overlay both attempts. At the first turn, see exactly where the core was, how much energy you lost finding it and whether the second attempt improved. Save that same flight as a test case for a change to XCSoar.

That one exercise exposes three gaps in today's build. The flight and the hints are coupled. The practice columns add energy without simulating the air across the wings. And the app cannot yet explain what happened on your own last flight.

| Our regional practice field | Our current cockpit |
| --- | --- |
| [![Free flight around Gawler showing off-route practice lift](preview/free-flight.webp)](free-flight.png) | [![XCSoar in the JS3 instrument panel](preview/JS3-XCSoar.webp)](JS3-XCSoar.png) |
| Keep the whole field available, even without a task. | Let the pilot choose how much help reaches the cockpit. |

## Scope and evidence

The [official download page](https://www.condorsoaring.com/v3downloads/) lists **3.1.0** as the simulator update. The [two editions](https://www.condorsoaring.com/v3whats-new/) are **Condor 3** and **Condor 3 XC**. I found no official Condor 4 release. XC adds several instruments and competition features, identified below.

This review compares published capabilities with the code and recorded tests of [Soaring Lab 0.1.0 on Windows](../STATUS.md), X-Plane 12.4.4 and bundled XCSoar 7.46.1. These are product and engineering observations for simulation. A controlled comparison of handling in the two simulators would require matched flights. Claims about gaps below apply to our setup, which can be extended by third-party plugins.

## Where the experience differs

| Pilot question | Condor's approach | What we have today | What to add |
| --- | --- | --- | --- |
| Which cloud should I aim for? | [Thermals grow and decay](https://www.condorsoaring.com/v3discover/). Sun exposure and land cover influence them. Streets form and dying clouds can leave sink. | X-Plane [has native thermal settings](https://www.x-plane.com/manuals/desktop/). Our [practice field](lift-layers.md) has fixed centres, one regional ceiling and no relationship to visible clouds. | Give each cell an age, width, strength, wind drift and height profile. Add cloud cues tied to cell age and some blue thermals. An old cloud should sometimes be a poor choice. |
| Which way should I turn? | [Condor models airflow and turbulence around thermals and sink between them](https://www.condorsoaring.com/v3whats-new/). | [Assist](../aircraft/lift/cell.h) samples one position and applies bounded forward force. The synthetic cell supplies no differential lift across the wings. | Test offsets to either side of a core and model the resulting roll response. Compare the first turn with the measured energy trace and XCSoar's thermal assistant. |
| Can I practise without seeing the answer? | [Task authors control thermal helper range and can penalise time using hints](https://downloads3.condorsoaring.com/manuals/Condor%203%20manual_en.pdf#page=38). | [Hiding markers resets our field](../aircraft/lift/plugin.cpp). The nearest-five list, bearing line and seven XCSoar waypoints can also reveal the answer. | Separate the simulated environment from hints. Give the pilot independent map, cockpit and outside-view choices, with a conspicuous assistance indicator and a single **Stop exercise** control. |
| What if I abandon the task? | [Weather zones](https://www.condorsoaring.com/v3whats-new/) can create local wind changes and convergence. | [Free flight](lift-layers.md) already covers a 160 km radius independently of the task. The nearest five are ranked by distance alone. | Preserve every practice cell. Offer a second ranking by estimated arrival margin, wind and expected remaining life. Show uncertainty where terrain or weather coverage is missing. |
| Will that ridge or wave work? | [Anabatic flow, lee turbulence and waves](https://www.condorsoaring.com/v3discover/) respond to terrain and atmospheric conditions. | [X-Plane models slope lift and lee descent](https://www.x-plane.com/manuals/desktop/). [Our shading](lift-layers.md) extrapolates from terrain and local conditions. Preview changes only the map. | Run a repeatable Aosta transect. Plot predicted bands against sampled vertical air motion and aircraft energy. Show misses as well as hits. |
| How can I learn from another pilot? | [Flight School](https://downloads3.condorsoaring.com/manuals/Condor%203%20manual_en.pdf#page=22) pairs commented demonstrations with attempts. [Multicrew](https://www.condorsoaring.com/v3whats-new/) offers instructor handover in two-seaters. | We have an illustrated guide and an offline ASK 21 example. [X-Plane offers tow, winch and an instructor station](https://www.x-plane.com/manuals/desktop/). | Start with short recorded demonstrations and scored attempts. Later add instructor annotations and extend telemetry to the two-seat ASK 21 for shared instruction. Keep the JS3 single-seat. |
| Where did I lose time or height? | [Analysis](https://downloads3.condorsoaring.com/manuals/Condor%203%20manual_en.pdf#page=67) combines tracks with altitude history. [Ghosts and IGC export](https://www.condorsoaring.com/v3discover/) support comparisons. | X-Plane [replays flights](https://www.x-plane.com/manuals/desktop/). Our [engineering recorder](../aircraft/flight/record.mjs) captures test runs. App replay uses a supplied flight. | Open the last session automatically. Synchronise the map, altitude, speed, energy and task events. Overlay a previous attempt, aligned by start or thermal entry. |
| Can I practise cross-country racing? | [Assigned areas, regatta starts, sectors, penalties and shared server rules](https://www.condorsoaring.com/v3discover/) support organised racing. | [Planner](../src/shared/task.ts) exports 2–10 points with 500 m cylinders as an unscored racing task. [XCSoar supports assigned areas](https://download.xcsoar.org/releases/latest/XCSoar-manual.pdf) and advances independently. | Verify a complete flight against both trackers. Then add gates, start and finish limits, assigned areas with minimum time, scored replays and an explanation for each penalty. |
| Can I use other gliders as clues? | [Condor 3 XC](https://www.condorsoaring.com/v3whats-new/) displays other pilots' height and climb rate. Its HAWK vario aims to reject gust effects. | Native multiplayer exists. The [managed feed](../engine/xcsoar.py) carries ownship GPS, airspeed, pressure altitude and total-energy vario. | Add an explicitly simulated companion track and test traffic display in XCSoar. Compare raw and filtered vario lag in gusts. Defer shared competition servers until conditions and scoring are reproducible. |

## Three experiments worth doing first

### 1. Gawler free flight · same sky, fewer clues

Give the pilot a choice of **Explore**, **Coach** and **Blind**. Explore shows all practice lift and the existing regional map. Coach fades the rings after the first climb and makes further hints available on request. Blind removes the synthetic locations from all displays, including the managed waypoint file. Keep measured instruments available. Reveal the field again during debrief.

Save the field origin, orientation, generation version, seed, simulator time, aircraft state, wind, task if any and hint history. Save cell state when exact reconstruction is uncertain. Keep force activation explicit, preserve the [existing interlocks](../aircraft/lift/README.md) and disarm on reset or loss of control. Hiding visual clues must never conceal whether force is enabled.

**First acceptance test.** Fly two passes with identical scripted inputs. Changing hints alone should leave the generated field and energy contribution unchanged. Repeat by hand and compare seconds from entry to the first sustained positive total-energy rate, height gained in the first two turns and time spent using hints. Include missed climbs in the results. Show core-position error only when the simulated field is known.

### 2. One JS3 flight · two XCSoar builds

[XCSoar already replays IGC and NMEA logs](https://download.xcsoar.org/releases/latest/XCSoar-manual.pdf#page=78), including in the [bundled version's source](https://github.com/XCSoar/XCSoar/tree/v7.46.1/src/Replay). Our [managed profile](../engine/xcsoar.py) disables automatic logging. The opportunity is to make a bug found in the cockpit reproducible at a desk.

1. Add **Record session**. Save the exact outgoing GPGGA, GPRMC and LXWP0 bytes with simulator timestamps. Keep a separate time-aligned log for wind, controls, bank, energy, force, field state and task events. Offer a simulation-labelled IGC export for track viewers.
2. Choose **Compare XCSoar builds**. Use isolated copies of the same profile, maps, waypoints, polar and task. Feed the saved stream to the bundled build and then a local fork with the live simulator disconnected. Keep traffic and online logging off.
3. Bookmark a missed turnpoint, delayed climb indication or unexpected final-glide estimate. Compare both screens at that instant. For automated numeric comparisons, instrument a test build to export the internal values. Our mirror alone supplies pixels.

**First acceptance test.** Replay a flight containing a pause, reconnect and cylinder crossing twice on the same build before trying a fork. Verify identical input bytes, no duplicate task event and matching displayed results within a declared tolerance. Track replay, instrument replay and re-flying the aircraft answer different questions.

### 3. JS3 fidelity · separate the air from the aircraft

Our [two paired straight passes](../aircraft/lift/README.md#paired-flights) gained **15.09 m and 15.05 m of energy height relative to markers alone**. Both assisted passes still lost about 10 m. That verifies a repeatable effect at one condition. We still need to establish whether a pilot can centre a climb by feel.

| Test | What to measure | Decision |
| --- | --- | --- |
| Still air, practice force off | Reciprocal runs near 107, 130 and 154 km/h, then flap, bank, mass and ballast changes. Record RES separately. | [Measured JS3 sink](../aircraft/flight/benchmark/report.md) differs from the XCSoar fit by −3.9%, +5.8% and +12.8%. Confirm the fast-flight discrepancy before tuning drag or scoring final glides. |
| Mirrored passes, calm native weather | Compare centre, left and right passes at matching speed and attitude. Log roll moment, speed, energy and pilot correction. | Expect near-zero added roll on centre and opposing responses on mirrored passes. Check that leaving the field removes the effect smoothly. |
| Turning and drifting cores | Repeat both turn directions with different winds, loads and frame rates. Compare the map, outside cues and recorded core at aircraft altitude. | A successful model should reward remaining near the rising air, expose surrounding sink and keep all three views aligned. |

The high-speed difference matters. At the report's reference conditions, **0.130 m/s** more sink over 10 km at 153.6 km/h amounts to roughly **30 m** extra height lost in still air. This extrapolates one test point. The [XCSoar curve](https://github.com/XCSoar/XCSoar/blob/v7.46.1/src/Polar/PolarStore.cpp#L155) is a comparison target, and the [RES has separate uncertainties](../aircraft/flight/README.md).

[Laminar's plugin interface](https://developer.x-plane.com/article/movingtheplane/) can apply forces and moments. Prototype a response derived from air samples along the span, then validate it against measured aircraft behaviour. A plugin moment by itself cannot establish an accurate atmospheric model. Avoid stacking synthetic assistance with another thermal provider during these tests.

## What to build and what to reuse

| Order | Deliverable | Relative effort | Reason to prioritise |
| --- | --- | --- | --- |
| 1 | Record and review a personal flight, replay into XCSoar, separate visibility from force | Medium | Makes every following change measurable and gives pilots a useful lesson immediately. |
| 2 | Still-air JS3 validation and a single drifting thermal with surrounding sink and wing response | High | Tests whether the aircraft and instruments reward the right decisions before scaling the field. |
| 3 | Cloud cues, regional differences and a diversion exercise, then Aosta ridge comparisons | High | Builds the skill of reading the sky and choosing alternatives away from a planned route. |
| 4 | Verified task exchange, assigned areas, scored local challenges and compatible ghosts | Medium to high | A pilot can repeat a challenge alone and share a track without running a server. |
| 5 | Live shared weather, instructor controls, competition hosting | Very high | Requires clock synchronisation, compatible environments and consistent adjudication across machines. |

**Benchmark an existing X-Plane option early.** [XP-Gliding](https://github.com/jlgabriel/xp-gliding) describes drifting thermals, cloud ageing, regional variation, training markers and wave. Run a separate trial with Soaring Lab assistance off. Compare cloud readability, JS3 response, repeatability and frame time. Check whether it exposes cell positions, timestamps and strength to Planner before considering integration. This is a candidate for evaluation, with compatibility still untested.

**Keep the map honest.** Give generated practice lift, measured aircraft history and predicted terrain lift distinct legends. In native weather the app has no complete catalogue of X-Plane cores. In a controlled lesson it can know every generated cell, including those far from the route. Preserve that distinction in the cockpit, the planner and the debrief.
