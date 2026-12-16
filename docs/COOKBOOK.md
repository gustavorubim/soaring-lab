# Soaring Lab cookbook

**Your first flight in the JS3, from installation to a seven-leg task in XCSoar**

Start over Adelaide in the unpowered JS3. Find a practice thermal, look for a second one off your route, then build a circuit and open it on the cockpit screen. You can stop after the free flight exercise and come back to the task another day.

[![The JS3 near Gawler with surrounding thermals and five nearby choices](preview/free-flight.webp)](free-flight.png)

*The arrow is your glider. In this example there are 40 practice thermals within 10 km. You can inspect any teal marker without planning a route.*

**Tested setup** · Soaring Lab 0.4.2 development build · X-Plane 12.4.4 · XCSoar 7.46.1 · Windows x64. This guide covers simulator exercises only. The aircraft, lift model and terrain estimates are experimental. Use real flight manuals and instruction for real flying.

## Choose a recipe

| I want to… | Start here |
| --- | --- |
| Fly straight from X-Plane | [Fly without the desktop](#fly-without-the-desktop) |
| Review my own flight | [Record and compare flights](#record-and-compare-flights) |
| Set everything up | [Install the app](#install-the-app) → [Install and verify both gliders](#install-and-verify-both-gliders) |
| Fly without learning the motor controls first | [Start over Adelaide](#start-over-adelaide) → [Find lift in free flight](#find-lift-in-free-flight) |
| Practise with moving cores and hide the rings | [Fly a changing sky](#fly-a-changing-sky) |
| Understand all the colours | [Read the lift layers](#read-the-lift-layers) |
| Fly a route or build my own | [Build a task](#build-a-task) → [Track a task and take a diversion](#track-a-task-and-take-a-diversion) |
| Put XCSoar in the cockpit | [Connect XCSoar](#connect-xcsoar) → [Set the map and units](#set-the-map-and-units) → [Load the task in XCSoar](#load-the-task-in-xcsoar) |
| Learn the flight computer | [Read XCSoar in flight](#read-xcsoar-in-flight) → [Use both mirrors](#use-both-mirrors) |
| Try the electric glider | [Launch the JS3 RES](#launch-the-js3-res) |
| Practise with X-Plane closed | [Replay a climb](#replay-a-climb) |
| Maintain the installation or test a fork | [Manage files and updates](#manage-files-and-updates) → [Try a local XCSoar build](#try-a-local-xcsoar-build) |
| Check a connection or fix a problem | [End a session](#end-a-session) → [Verification and troubleshooting](#verification-and-troubleshooting) |

**How to follow along.** Bold labels are controls to look for. An arrow between labels means choose them in order. Each exercise ends with something you can check. On a smaller screen, scroll inside the right panel for more controls. Click a screenshot for a larger view.

## Fly without the desktop

1. With X-Plane closed, unzip **SoaringLab-JS3-0.4.3.zip** into an empty `Aircraft/Soaring Lab` folder. If both JS3s are already installed at this version, skip extraction. Leave the desktop app closed.
2. Choose **JS3 Rapture 18 m** in X-Plane for an unpowered flight or **JS3 RES** for [electric launch](#launch-the-js3-res). Set the simulator weather normally. The glider needs neither a Web API connection nor a separate XCSoar installation.
3. With instrument power and avionics on, wait a few seconds for XCSoar to start on the portrait screen. Review any first-run notice in the XCSoar window. Use the lower left button to return to **Flight** and again for **Systems**. You can also use **Plugins → JS3 flight computer → Flight / Systems**.
4. For a high airborne start, check the controls before unpausing. If you want neutral glide settings, click the top centre bezel above 75 m AGL. The command sets the flaps, trim and airbrakes once. Your saved controls otherwise stay as you left them.
5. To test the ballast, start with equal water in both wing stations. On **Systems**, click **Dump water** and watch the total mass and water decrease together. Click **Stop water dump**. An imbalance inhibits draining. Start a fresh flight to refill.
6. Return to the map with the lower right **XCSoar** button or **Plugins → JS3 flight computer → Open XCSoar**. This also restores a minimized client. Use the XCSoar window for input, keep it open behind X-Plane and unpause for GPS updates. Reconnecting after switching aircraft can take about 30 seconds.

**Separate profiles.** The aircraft starts the bundled client with data under `%LOCALAPPDATA%\SoaringLab\AircraftData`. It streams GPS, airspeed, pressure altitude and total energy over loopback. It can read existing Adelaide and Alps maps downloaded through Soaring Lab. For a desktop task or development build, use [Connect XCSoar](#connect-xcsoar) before loading the aircraft. The two profiles keep their own tasks and device settings. Close both clients before updating the aircraft.

![XCSoar running on the JS3 RES center display at Adelaide without the desktop app](preview/JS3-XCSoar-Adelaide.jpg)

## Record and compare flights

1. In X-Plane, choose **Plugins → JS3 flight computer → Start / stop flight recording**. Check for **REC** on the native display. Fly for at least a minute. Select the command again to finish. X-Plane saves a timestamped CSV in `%LOCALAPPDATA%\SoaringLab\Flights`. Paste that path into File Explorer.
2. In **Training**, choose **Open CSV**. You can review a flight with X-Plane closed. With no previous recording, **Try example** opens a short pass recorded in the simulator using Coastal front near Adelaide.
3. Alternatively click **Record flight** while the app is connected. Switch to Planner and keep flying. Stop from the recording badge or return to **Training → Stop & save**. The app keeps the latest flight locally. Use **Export** before replacing it.
4. Press **4×** or scrub the timeline. The track is north up. Green shows positive total energy, orange negative and blue powered flight. Read altitude, airspeed, total energy and bank for the selected sample. **Compare a flight** overlays another CSV in purple, aligned by location and elapsed time. Fly from the same start for a useful comparison.
5. Choose **Core finder**, **Three turns** or **Distance**. Aim for a sustained climb, three climbing circles or 10 km of ground track. The last-circle offset points toward stronger samples relative to the circle centre. Wind drift and pilot manoeuvres affect this estimate. Powered segments are excluded from the climb measurements.
6. Move **MacCready** to compare still-air cruise speeds at the recorded mass. This exercise uses the prototype polar over a limited range. It does not model terrain clearance, headwind or applicable airspeed limits.

[![Training with a recorded Coastal front pass, flight readings and the challenge selector](training.png)](training.png)

## Install the app

### Windows with the full simulator integration

1. Install X-Plane 12 and the scenery you want to use. For this tutorial, choose the area around Adelaide in South Australia. Start X-Plane once, confirm you can load a normal flight, then close it.
2. Sign in to GitHub and open [Soaring Lab desktop builds](https://github.com/gustavorubim/soaring-lab/actions/workflows/desktop.yml). Pick a successful run on **main**. On the run summary, scroll to **Artifacts**. Choose **desktop-windows-2022**. This is the Windows package even if your PC runs Windows 11. If the artifact has expired, use a newer successful run. [GitHub's download instructions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts) show the page.
3. Extract the downloaded ZIP. Look for `Soaring-Lab-0.4.3-x64-Setup.exe`. The version number can change. The separate `SoaringLab-JS3-0.4.3.zip` contains just the aircraft. Leave it zipped when using the app installer.
4. This preview is unsigned. Verify the repository and build you downloaded. If Windows blocks it or you cannot verify the source, stop and use the [local build instructions](packaging.md).
5. Run Setup, choose the install location for **Soaring Lab**, and finish. Open **Soaring Lab** from the Start menu. X-Plane has its own folder, which you will select in the next exercise. The Windows build includes Python, XCSoar, both gliders and their plugins.
6. Check the five tabs across the top. **Hangar** manages aircraft. **Flight lab** starts and monitors a flight. **Planner** shows live lift and routes. **Training** reviews your own flights. **Flight replay** plays an offline recording. The book icon opens **Quick start**. Use **Go to Hangar** or the **×** to leave it.

[![Hangar with four navigation tabs, aircraft choices and Install and manage at bottom right](cookbook/hangar.webp)](cookbook/hangar.webp)

**Check** · The 3D glider appears in Hangar with X-Plane closed. If you want to test the app before installing aircraft, [play the offline recording](#replay-a-climb).

### macOS and Linux

Download **desktop-macos-15** for Apple silicon or **desktop-ubuntu-22.04** for Linux x64 from the same run. Extract the artifact, then unpack the Mac app ZIP or use the Linux AppImage or tar archive. Install Python 3. The Mac preview is ad hoc signed and lacks notarization. See [platform setup and local XCSoar paths](packaging.md) for details.

Use the unpowered JS3 on these systems. Both aircraft models ship, but the native RES controller, 3D lift plugin, managed Windows XCSoar package and mirrors require Windows. You can work on a draft and replay without those plugins.

## Install and verify both gliders

**First, explore Hangar.** Switch between **RES · Self-launch** and **Pure glider**. Drag the exterior to orbit, use the wheel to zoom and try **Side**, **Top** and **Cockpit**. The circular arrow resets the camera. The corner icon expands the preview and returns it to normal. The variant selection changes this preview only. The installer always includes both models.

**Inspect the red master guard.** Choose **RES · Self-launch → Cockpit → Master close-up**. Drag across the panel to pan and scroll to zoom. Click **Cockpit** to return to the pilot's view. The Hangar shows the aircraft at rest. Operate the switch in X-Plane.

![Master close-up in the desktop Hangar](preview/JS3-master-hangar.png)

[![Static cockpit preview with the centre display dark](cookbook/cockpit.webp)](cookbook/cockpit.webp)

*The dark screen here is normal. You will check the working display inside X-Plane.*

1. Close X-Plane before installing, repairing, removing or restoring aircraft.
2. Open **Hangar → Install & manage**. Match the numbered path to the copy of X-Plane you actually run. Choose **Use 1**, **Use 2**, etc. according to the list. If there is no match, use **Browse…**. Without a detected installation, the folder picker opens directly.
3. Select the **root** folder containing `X-Plane.exe`, `Aircraft` and `Resources`. For example, select `C:\X-Plane 12`. Going one level into `Aircraft` will fail the folder check.
4. In **Install both JS3 variants**, check the destination and select **Install**. In the second prompt, review the folder and confirm **Install**. Wait for **Installed and verified**.
5. Open **Install & manage** again. Select the same root. Read the verification result and choose **Close**.

| Choose the simulator | Read the result |
| --- | --- |
| [![Two detected paths and a Browse option](cookbook/folder.jpg)](cookbook/folder.jpg) | [![40 aircraft files verified, installed legacy and three additional files](cookbook/verified.jpg)](cookbook/verified.jpg) |
| The path list can contain different capitalizations of the same Windows folder. | This example was installed manually. **Installed legacy** means there is no current installation receipt. All 40 bundled files still matched. |

**Check** · This Windows build reports **40 aircraft files verified**. Extra files can include preferences or liveries. A later build may have another count. In your simulator folder, confirm this layout if you need to troubleshoot.

```text
X-Plane 12/
  Aircraft/
    Soaring Lab/
      JS3/
        JS3.acf
        JS3_RES.acf
        Airfoils/
        objects/
        plugins/       (Windows)
```

**Aircraft only.** With X-Plane closed, extract the standalone aircraft ZIP into an empty `Aircraft/Soaring Lab` folder. Check for the layout above. A second nested `JS3/JS3` directory prevents Flight lab from finding its launch path. The managed installation is easier to update.

## Fly the stock ASK 21

1. On Windows, close X-Plane. If you already have an older Soaring Lab JS3, update it in **Hangar → Install & manage** first. You can skip the JS3 entirely on an ASK-only installation.
2. Select **Hangar → Global weather** and choose your X-Plane 12 folder. Install the plugin or check that it verifies. It lives in `Resources/plugins/SoaringWeather`. The installer leaves Laminar's aircraft alone.
3. Start X-Plane. In **Flight lab**, select **ASK 21 · Laminar Research**, **Adelaide** and **Airborne**. Leave native thermals off. Choose **Start flight**. This replaces the current flight and pauses at 2,100 m MSL. For a winch or tow, start from X-Plane's flight configuration instead.
4. Once the aircraft loads, select **Open XCSoar**. Keep the XCSoar window open. It receives GPS, airspeed, pressure altitude and total energy. Use the separate window or the mirror in Planner. The JS3 also has a cockpit display. Close and reopen XCSoar when switching between aircraft so it loads the correct polar.
5. In **Soaring weather → Configure**, select **Club day** and **Explore**. For the Adelaide test use 3 kt wind from 270°, 3.6 m/s peak lift, 3,200 m base and 10% gust. Apply to X-Plane. This replaces regional weather. Resume the flight to place the field.
6. Choose **Practice lift** once gliding, above 75 m AGL and between 18 and 65 m/s true airspeed. The cyan rings indicate practice locations. **Markers** alone supplies no lift. Compare the applied value in Flight lab to the total-energy gauge. Use **Planner → Free flight** for nearby alternatives. Moving thermal locations are shown in Planner and X-Plane, not exported as static XCSoar waypoints.
7. Choose **Off** to clear the field. Restore your preferred weather in X-Plane. To remove the plugin, close X-Plane and return to **Hangar → Global weather**.

Other aircraft marked as gliders by X-Plane can use the same plugin. Load them in X-Plane, then open XCSoar and select the appropriate polar in their separate profile. Only the ASK 21 and JS3 family have automatic performance presets.

## Start over Adelaide

1. Start X-Plane 12. Let it finish loading. Leave it open on the same computer as Soaring Lab. If the app is waiting at the main menu, load a normal flight first.
2. In **Flight lab**, use the choices below. The dark strip reports the aircraft **currently** loaded. The form describes the **next** flight.
3. Choose **Start flight**. The prompt asks **Replace the current X-Plane flight?** Save anything you need first. Select **Start flight** again when ready. **Cancel** leaves the session alone.
4. Wait for `JS3.acf` in the dark strip. An airborne start runs briefly, sets the third flap position, stows the spoilers and centres the elevator trim. It then pauses so you can arrange the windows. Check your controls before resuming. Select **Panel view** to look down at the instruments and **Forward view** to return to the normal view.
5. Briefly resume the simulator. Confirm the strip says **Live** and the values change. Pause again to read the next steps.

| Field | First exercise | Other choices |
| --- | --- | --- |
| Aircraft | **JS3 · Unpowered** | **JS3 RES · Electric** for the motor exercise |
| Location | **Adelaide · YPAD** | **Aosta · LIMW** in the Alps, with the matching scenery |
| Start | **Airborne · 2,100 m** | Aosta starts at 2,850 m. **Runway** starts on the ground. A pure glider needs a launch method there. |
| Sky | **Few clouds** | **Scattered clouds** for another cloud preset |
| Native thermals | **Off** | 200, 400, 600 or 800 ft/min of X-Plane thermal activity |

[![Airborne JS3 near Adelaide, with the next-flight form on the left and markers on the right](cookbook/first-flight.jpg)](cookbook/first-flight.jpg)

*The screenshot was taken after enabling Markers. The small map at right is the first core only. The air start is near Gawler, north of Adelaide airport.*

**Check** · The example reads 106 km/h indicated airspeed, 2,097 m above mean sea level (MSL) and −0.13 m/s total energy (TE). Your values will vary. TE accounts for changes in both speed and height. A positive reading alone does not identify a thermal.

### Check the controls

Use your X-Plane joystick or keyboard settings to inspect the assignments. In the simulator, check pitch, roll and rudder movement, trim, flap positions, airbrakes and the main wheel. Check wheel brake and throttle before the RES exercise. The app leaves these assignments to you.

| Simulator action | X-Plane command to search for |
| --- | --- |
| Flaps | `sim/flight_controls/flaps_up` and `sim/flight_controls/flaps_down` |
| Airbrakes or spoilers | Speedbrake axis or `sim/flight_controls/speed_brakes_toggle` |
| Main wheel | `sim/flight_controls/landing_gear_toggle` |
| Canopy | `sim/flight_controls/canopy_toggle` |
| Tow or winch release | `sim/flight_controls/glider_all_release` |
| Total-energy audio | `sim/systems/total_energy_audio_toggle` |

For an X-Plane tow exercise, choose the unpowered **Jonker JS3 Rapture 18 m** in X-Plane’s glider category and set up the launch there. The desktop start menu offers runway and airborne starts. See the [model and control notes](../aircraft/flight/README.md).

## Fly a changing sky

**Goal** · Try an evolving field with or without visual help. For the fixed seven-core task later in the guide, skip this exercise or stop the day and reload the flight afterwards.

1. Load the JS3 airborne over Adelaide. Start with zero ballast. The **Water ballast** menu adds mass at flight creation. You can use up to 158 kg in the glider or 55 kg in the RES. The two wing tanks share the load. Drain water from the cockpit Systems page.
2. In **Flight lab → Soaring weather → Configure**, select **Club day**. Leave the base at 2,700 m MSL, above the starting altitude. Pick **Explore**.
3. Click **Apply to X-Plane**. This replaces regional winds, turbulence and cloud layers and disables native thermals. Resume the simulator for a few seconds. The field starts with markers and no extra force.
4. Open **Planner → Free flight**. Watch how the radii and strengths change. Choose **Assist** in Planner or **Practice lift** in Flight lab to feel the sink near the edge and a roll cue as one wing reaches the core first. The live applied value in Flight lab measures the contribution from the plugin. Compare it with total energy on the variometer.
5. Back in **Soaring weather**, select **Blind**. The thermal symbols disappear from the simulator and map while the lift continues. **Coach** hides them after 90 seconds from field placement. Select **Explore** to see them again. Relaunch XCSoar if an earlier fixed task left thermal waypoints visible.
6. Use **Stop field · keep weather** to remove the field. Reload your original weather separately in X-Plane. To follow the fixed-field exercises below, load a fresh Adelaide start and select **Markers**.

**Try Coastal front.** Apply this preset over Adelaide and enable Practice lift when airborne. With hints and thermals visible, the dashed teal line in Planner marks a moving convergence band. Cross it, fly along it, then switch to Blind. Use **Save weather** to export a small JSON file. **Load weather** brings the settings back for review. Press **Apply to X-Plane** to use them. Repeat from the same location, heading and time for a similar exercise.

[![Soaring weather controls with five presets and three hint modes](soaring-weather.png)](soaring-weather.png)

[![Inspecting a moving core in Planner with 37 options within 10 km](soaring-map.png)](soaring-map.png)

See [day settings, live readings and limitations](soaring-weather.md). The screenshots of fixed thermals and some cockpit close-ups later in this guide show the earlier build.

## Find lift in free flight

**From the JS3 cockpit** · The switch marked **VARIO AUDIO** above the round
blue gauge toggles X-Plane's total-energy sound. With the avionics on, it
starts enabled. The blue gauge measures energy gain or loss in m/s.

For a simulator practice run, glide above 75 m AGL, motor off, between
18 and 65 m/s true airspeed (upper limit excluded). Click the **clock at the
bottom of the violet instrument** to start practice lift. The aircraft can
place a field even with the desktop closed. If rings are already visible,
the button uses that field. Clicking again returns to **MARKERS**.

- **MARKERS** means the rings give visual guidance only.
- **INHIBIT** shows why practice lift is unavailable. After a ground start
  or a powered climb, wait for **MARKERS** and click again.
- **LIFT ON** shows **NEUTRAL**, **UPDRAFT** or **SINK**. A weak updraft
  can reduce the glider's sink rate without producing a positive TE reading.
  Watch for positive TE near the core. **CEILING** means the thermal layer
  ends below you. The app's **Off** restores the clock.

**Goal** · Find two options around the glider without creating a task. Keep the practice field in place through the XCSoar exercise.

1. Open **Planner → Free flight**. If offered, click **Get map**. Adelaide is about 2 MB and the Alps about 40 MB. Wait for roads and place names. The download is stored locally. The grid also works without the download.
2. Under **Training lift**, choose **Markers**. If you already see teal cores, leave the field in place. If you only see one marker, use **Place regional field**. Resume X-Plane briefly so the plugin can place the field, then pause.
3. Find the navy glider arrow and **T1**. Placement starts roughly 800 m ahead along your track, or heading at low speed. The **Nearby thermals** list appears on the right in **Free flight**.
4. Read the count at top left and the five nearest entries at right. In this flight, T1 is 0.7 km away at 098° true. A second option, **T9**, is 2.1 km away at 242° true. Click that row or any other teal core. A dashed line joins the glider to the selected core.
5. Click the same core on the map again for a closer view. The inner circle has a 100 m radius. The dashed outer edge is 300 m from the centre. Click the distance readout **×** or an empty patch of map to dismiss the selection.
6. Drag to pan. Scroll to zoom around the pointer or use **+** and **−**. Click the **within 10 km** badge to fit the nearby choices. The four corners fit the practice area. The crosshair resumes following the glider.
7. Zoom farther out and inspect a point outside the local list. The badge counts cores around the aircraft, even when the map is panned elsewhere. The list is a shortcut. You can choose other cores directly on the map.

[![T9 selected southwest of the JS3 with a 2,082 m bearing line at 242 degrees true](preview/inspect-lift.webp)](inspect-lift.png)

*The list rounds to kilometres. The readout gives metres. These are horizontal distances. Neither display checks terrain clearance, wind-adjusted glide range or whether you can reach the core.*

### Decide what the simulator should do

| Choice | Effect |
| --- | --- |
| **Off** | Clears the simulator practice field and disarms assistance. X-Plane weather is unchanged. |
| **Markers** | Shows cyan rings and a trail in X-Plane. The practice cores supply no extra energy. |
| **Assist** in Planner or **Practice lift** in Flight lab | Enables an experimental energy contribution inside eligible columns. It uses a bounded forward force, peaking at a 2 m/s climb equivalent. The glider can still lose height. |
| **Recenter regional field** | Sets up a new field from your present position and track, with assistance off. Unpause briefly. Your existing saved turnpoints keep their original locations. |

[![Cyan training rings seen ahead of the glider in X-Plane](preview/Thermal-chase.webp)](Thermal-chase.png)

**Try a comparison.** Leave native thermals off. Fly past a core in **Markers** and watch TE. Select **Assist** for a second pass. Watch the TE trend as the distance falls and rises. Return to **Markers** afterwards. For flight-model measurements use **Off**.

The Windows plugin requires flight above 75 m above ground level (AGL), true airspeed from 18 to below 65 m/s and, in the RES, reported motor power below 300 W. The app shows **indicated** speed in km/h. Assistance disarms outside its limits. The displayed thermal top is in **MSL**. Assistance tapers in the last 75 m below the top. See the [simulator model and limits](../aircraft/lift/README.md).

**Check** · The regional field reaches 160 km from the first core within the [supported placement limits](../aircraft/lift/README.md). The Planner shows the whole practice field. X-Plane draws nearby rings within about 7 km. The free-flight list and all these markers work with an empty task. The two supported regional maps follow the aircraft in Free flight. Elsewhere you get a local grid.

## Read the lift layers

The **Lift layers** button controls what you see on the map. The **Training lift** buttons control the simulator. To practise with fewer visual hints while leaving the field running, uncheck **Practice thermals** in the layer panel.

| Simulator wind | Hypothetical wind |
| --- | --- |
| [![Layer panel with all four overlays enabled and calm simulator wind](cookbook/layers.jpg)](cookbook/layers.jpg) | [![Wind preview with direction, speed and stability controls](cookbook/wind.jpg)](cookbook/wind.jpg) |
| The example shows 8,049 training cores across the field. Only 40 are within 10 km. | The amber label stays visible during preview, even after closing the panel. |

| Overlay | How to use it |
| --- | --- |
| **Practice thermals** | Teal dots at wide zoom, rings when closer. These are Soaring Lab's generated locations. The app cannot enumerate X-Plane's own thermal centres. |
| **Ridge potential** | Blue highlights slopes facing the wind. It needs terrain and sufficient wind. |
| **Wave potential** | Purple marks possible areas downwind of pronounced crests. Strong wind and a stable layer are required. Sink can occur inside the shading. |
| **Energy trail** | Green shows measured TE above +0.3 m/s, amber below −0.3 m/s and grey near neutral. Any assistance contributes to the reading. The 3D trail appears after a short delay. |

### Try the Aosta wind exercise

1. In **Task**, choose **Aosta · LIMW**. Use **Get map** if needed. The region selector changes the planning map and draft. Your X-Plane flight remains in place.
2. Open **Lift layers** and enable **Ridge potential** and **Wave potential**. Select **Preview**, set **Wind from** to 270°, speed to about 25 kt and check **Assume stable air**.
3. Close the panel with **×** and zoom out until you see both sides of the valley. Reopen it and uncheck stability. Watch the purple shading disappear. Try reversing the wind and compare the blue slopes.
4. Restore **Simulator** and return to **Adelaide · YPAD**. If you want to fly the Alps, set up a separate Aosta flight in Flight lab.

[![An Aosta task surrounded by blue windward slopes and purple lee areas under preview wind](preview/wave-preview.webp)](wave-preview.png)

**Check** · The amber label disappears when you return to **Simulator**. Calm conditions can leave both layers clear. Simulator mode samples wind at the aircraft and applies it across the region. Vertical air speed in the panel is one local reading. These estimates do not add lift or change weather. [How the estimates work](lift-layers.md).

## Build a task

A **task** is an ordered list of points. The first is the start, the last is the finish and the points in between are turns. A closed circuit repeats the first point at the end. The orange circles are 500 m task cylinders. A thermal inside one has its own smaller rings.

**Before editing** · The app saves one draft per region automatically. **Practice loop** and **Try a triangle from air start** replace the displayed draft. Use **Save to XCSoar** first if you want an independent copy of a valid route. The current Planner cannot import that file back into its editor.

### Recipe A · The seven-core circuit

1. Return to your Adelaide air start with the regional field showing. Choose **Planner → Task → Adelaide · YPAD**. Use **Show controls** if the mirror is open.
2. Select **Practice loop**. If the button says **Add YPAD**, check that your JS3 is in this region, place the field and briefly unpause.
3. Choose **Fit task**. Look for a dashed orange loop linking T1 through T7. The shared start and finish badge reads **1/8**.
4. Scroll down the right panel. Count eight rows, with **Lift 1** repeated at the end. That gives seven legs and roughly 22 km. Other teal cores remain available along the way.

[![Seven-core task with T12, T14 and other possible diversions inside the orange loop](preview/planner.webp)](planner.png)

### Recipe B · A first triangle with no simulator

1. Choose **Planner → Task**, select the region and start with an empty draft. **Clear** removes the current draft. **Undo** restores the previous edit when available.
2. Select **Try a triangle from air start**. Look for **Air start → East gate → North gate → Air start**.
3. Choose **Fit task** and inspect the four rows. Compare the total with the distance printed under each turn. You can [save it for XCSoar](#load-the-task-in-xcsoar) before starting X-Plane.

### Recipe C · Draw your own route

1. Choose **Add points**. Click the departure location, a turn east of it and a turn north of it. Spread them several kilometres apart. A drag pans the map. A click near a visible core, airport or existing point snaps to it.
2. Choose **Done** to return to inspecting the map. Click each name to rename it. Use **↑** or **↓** to reorder a row and **×** to remove one. To replace a position, remove it, add the new point and move it into order.
3. Choose **Close circuit** to append a copy of the start. Leave it open for a one-way task. The button needs room for another point and enough distance between your last point and the start.
4. Confirm **2–10 rows**, including any repeated finish. Keep consecutive points **more than 1.01 km apart** and enter a nonblank name of at most 36 characters for each. Use **Undo** immediately if you make a mistake. There is one previous edit.
5. Select **Fit task** again. If an orange turn is covering a core, zoom in. The dark teal arrow and orange number refer to different things.

## Track a task and take a diversion

1. With a JS3 live in the same region, finish editing. Scroll the right panel down and select **Track task**. You can arm tracking while paused. Resume in X-Plane for position updates.
2. Read the banner. In this example, **Lift 1 · 0.7 km · 98°T** means the start is ahead at a true bearing of 98°. The banner first asks you to enter the start cylinder, then to exit it.
3. Cross inside the 500 m circle and continue outside. Check that the highlighted row advances. Each later cylinder advances on entry. The finish reports altitude change from the start entry.
4. To inspect a diversion, leave **Add points** off and stay in **Task**. Click a teal core outside the route. Follow its bearing line as a visual reference. Dismiss its distance chip to return your attention to the orange target. The route and tracking target stay in place.
5. Switch to **Free flight** for the nearest-five list and an unobstructed map. This suspends local task progression. **Task** brings back your route. If you crossed a cylinder while tracking was suspended, check the next target.
6. **Stop tracking** resets the local progress. Editing also resets it. Exporting is separate. This practice tracker samples your position and does not score competitions.

| Find both actions below the list | Read the active target |
| --- | --- |
| [![Eight points followed by Track task and Save to XCSoar](cookbook/task-save.jpg)](cookbook/task-save.jpg) | [![First row highlighted with a banner asking for start entry](cookbook/task-track.jpg)](cookbook/task-track.jpg) |

**Check** · Planner counts the current target row, including the start. Its first banner can say **Leg 1 of 8** while XCSoar correctly lists **7 legs** between the eight rows.

## Connect XCSoar

XCSoar is a separate flight computer. Soaring Lab starts it with a simulator profile, sends flight data and displays a copy of its window. There are three different ways information reaches it.

| Information | When it changes | How to refresh |
| --- | --- | --- |
| Position, time, speed, altitude and TE | While a JS3 is flying and simulator time advances | Resume X-Plane |
| **SIM Thermal** waypoints | Once at managed XCSoar launch | Close XCSoar, check field placement in Planner, then use **Open XCSoar** again |
| A route saved as a `.tsk` file | Each time you export | Load the file you want in XCSoar's Task Manager |

### First connection

1. With the JS3 loaded, use **Planner → Free flight**. Get the region map and place the field before launching XCSoar if you want the seven exercise waypoints.
2. In the Soaring Lab header click **Open XCSoar**. Find the separate window, read its first-run notice and complete any initial screens. The app supplies the device configuration. Keep the window open and unminimized.
3. Resume X-Plane briefly. Look for **XCSoar · Connected** in Soaring Lab. Check that position and altitude in XCSoar respond to the flight. Pause again to explore the menus.
4. **Double-click an empty area inside the moving map**, away from the instrument boxes. The menu appears along the bottom and right. If it times out, double-click again. Single-clicking the map instead opens a list of nearby objects. Choose **Close** to return.
5. Choose **Config → Devices**. Device A should show **LXNAV on TCP client** with `127.0.0.1` and a port chosen for this session. Leave the device settings alone. **Monitor** lets you inspect incoming sentences while X-Plane runs. Close it and return to the map.

| 1 · Main menu | 2 · Config | 3 · Devices |
| --- | --- | --- |
| [![XCSoar map with Nav, Display, Config and Info along the bottom](cookbook/xc-menu.jpg)](cookbook/xc-menu.jpg) | [![XCSoar Config menu showing Configuration, Planes, Devices, Flight Setup and Wind](cookbook/xc-config.jpg)](cookbook/xc-config.jpg) | [![Device A with local LXNAV TCP client and No data while paused](cookbook/xc-device.jpg)](cookbook/xc-device.jpg) |

**Check** · These images were captured while paused. **No data** and **GPS not connected** can appear after a pause because simulator time stopped. Resume before diagnosing a broken link. The port in the picture is an example. X-Plane's Web API on 8086 and XCSoar's temporary TCP port serve different connections.

## Set the map and units

### Choose the terrain file

1. In Soaring Lab, use **Planner → Task** to choose the region and **Get map** if needed. If XCSoar was already open during download, close and reopen it through the app.
2. In XCSoar, double-click the map and select **Config → Configuration**. Choose **Site Files** in the left column and **Site Files** again in the right.
3. Click the **Map database** row. Choose `AUS_ADELAIDE.xcm` for Adelaide or `ALPS.xcm` for Aosta and click **Select**. Use **Back → Close**. Follow any restart prompt using **Open XCSoar** in Soaring Lab.
4. Check that the correct terrain appears. If the practice labels disappear after a site change, leave the field placed and restart XCSoar through the app to refresh the launch snapshot.

| Two Site Files selections | The local map choices |
| --- | --- |
| [![Site Files selected in the left and right columns](cookbook/xc-sites.jpg)](cookbook/xc-sites.jpg) | [![Map database with ALPS.xcm and AUS_ADELAIDE.xcm and Select at bottom left](cookbook/xc-maps.jpg)](cookbook/xc-maps.jpg) |

The planner and XCSoar can use the same downloaded files, but they choose the displayed region independently. On Windows the managed files live in `%LOCALAPPDATA%\SoaringLab\XCSoarData\maps`. Changing the map in either app does not move the aircraft.

### Match the units

Open **Config → Configuration → Setup → Units → Preset**. The sample profile uses **American**. Choose **European** if you prefer a metric starting point, then check the unit labels. Use **Select → Back → Close**. To leave the preset unchanged, choose **Cancel** in the list.

| Find Units under Setup | Pick a preset |
| --- | --- |
| [![Setup category with Units between Logger and Network](cookbook/xc-setup.jpg)](cookbook/xc-setup.jpg) | [![Preset choices with American selected](cookbook/xc-units.jpg)](cookbook/xc-units.jpg) |

**Check** · In the example, a 500 m task cylinder appears as **0.3 mi**. Look at the distance unit before comparing the route lengths. The app displays altitude in metres and speed in km/h.

## Load the task in XCSoar

### Export from Planner

1. Return to **Planner → Task** and inspect the point order. If the mirror is open, select **Show controls**. Scroll **inside the right panel** to the bottom of the list.
2. Choose **Save to XCSoar**. Note the timestamp in the proposed file name. Select **Save task** and wait for the saved message.
3. Windows stores the file in `%LOCALAPPDATA%\SoaringLab\XCSoarData`. The screenshot sequence uses a previously named example, **Soaring Lab - Adelaide 22 km.tsk**. Your new file will look like **Soaring Lab 2026-12-14T00-28-28.tsk**. Look for the name you just recorded.

[![The Save task confirmation showing the timestamp and the reminder to load it in XCSoar](cookbook/export.jpg)](cookbook/export.jpg)

### Import, verify and activate

1. Switch to the real XCSoar window. Double-click the map. Choose **Nav → Task Manager**. If you are already navigating another task, save it first using the wrench tab and **Save**.
2. Find the **wrench** at the top right of the tabs. That is **Manage**. The connected-dots icon on the left is **Turn Points**. An empty list at this point is normal.

| Nav menu | Empty Turn Points page | Wrench tab |
| --- | --- | --- |
| [![Task Manager at the top of the Nav menu](cookbook/xc-nav.jpg)](cookbook/xc-nav.jpg) | [![Empty Racing task showing Add Turnpoint and wrench tab](cookbook/xc-turnpoints.jpg)](cookbook/xc-turnpoints.jpg) | [![Manage with Browse between Declare and Save](cookbook/xc-manage.jpg)](cookbook/xc-manage.jpg) |

3. Select **Browse**. Highlight your exported file. Read the summary along the bottom. The example is a Racing task with seven legs. Select **Load**, then confirm **Yes** for the correct filename.
4. In **Turn Points**, check **S** for the start, **T1** through **T6** for the intermediate turns and **F** for the finish. For the practice loop the first and last should be the same place. XCSoar may match the coordinates to existing waypoint names such as **SIM Thermal 1**. A row labelled **T1: SIM Thermal 2** means the first turn after the start is at thermal 2.

| Select your file and Load | Confirm the name | Verify the sequence |
| --- | --- | --- |
| [![Adelaide task highlighted, seven legs and Load button at lower left](cookbook/xc-browse.jpg)](cookbook/xc-browse.jpg) | [![Load the selected task confirmation](cookbook/xc-confirm.jpg)](cookbook/xc-confirm.jpg) | [![Start at SIM Thermal 1, six intermediate turns and finish back at SIM Thermal 1](cookbook/xc-loaded.jpg)](cookbook/xc-loaded.jpg) |

5. Click the **small course thumbnail** at the extreme top right to enlarge it. Follow the arrows around the loop and compare the shape with Planner. Click the enlarged map to return.
6. Select the **Close tab** beside the gear. To use this task, choose the **wide Close button** on that page. If you were just inspecting the file, choose **Revert Changes** and then **Close**. The saved file stays available.

| Check the direction | Decide whether to use it |
| --- | --- |
| [![The seven yellow cylinders and direction arrows on the enlarged route preview](cookbook/xc-course.jpg)](cookbook/xc-course.jpg) | [![Close tab with separate Close and Revert Changes buttons](cookbook/xc-close.jpg)](cookbook/xc-close.jpg) |

**Check** · After accepting, look for the route on the moving map. Resume the simulator and compare the first target with Planner. **Track task** operates Soaring Lab's own tracker. Loading a task in XCSoar operates XCSoar's navigation. They can advance separately. After editing a route, export and load the new file again.

## Read XCSoar in flight

### Learn the moving map

1. Give the XCSoar map focus. Use **Up** to zoom in and **Down** to zoom out with the default desktop controls. Watch the scale at lower left. Try a scale of 10 km or closer for the exercise markers.
2. Find the short labels **SL-L1** through **SL-L7**. These are the launch-time circuit waypoints. Thousands of extra regional cores stay in Planner. A point outside that set can still be included in your exported task.
3. Single-click near a symbol. The **Map elements at this location** list can contain multiple objects. Read the selected name before choosing **Details**. Choose **Close** to leave your navigation alone. **GoTo** changes your navigation target. Use Planner's bearing line when you just want to look.
4. Double-click the map to explore **Display** for map presentation or **Info** for flight information. **Nav → Waypoint List** helps locate a named point. **Nav → Previous Turnpoint** and **Next Turnpoint** are manual task controls when available. Check the active target before using them.

| Fresh position fix | After a pause | What a single click finds |
| --- | --- | --- |
| [![Glider at Gawler with 2,097 m GPS altitude, 1,937 m above terrain and 63.3 kt ground speed](cookbook/xc-fix.jpg)](cookbook/xc-fix.jpg) | [![XCSoar map around Gawler with SL-L labels, a paused GPS warning and InfoBoxes](cookbook/xc-paused.jpg)](cookbook/xc-paused.jpg) | [![Map elements selecting Gawler Street with Details, GoTo and Close](cookbook/xc-elements.jpg)](cookbook/xc-elements.jpg) |

**Read the first picture.** The glider symbol is just east of Gawler. **Alt GPS** shows 6,881 ft, with **2,097 m** printed underneath. That matches the Flight lab strip. **H AGL** shows **1,937 m** because the ground here is about 160 m above sea level. The waypoint distance can stay blank until you choose a target. In the second picture, the last position has expired during a pause.

*In the right image a click near a practice label selected Gawler Street. Zoom in or use the waypoint list if a different object is selected.*

### Read the InfoBoxes

These are the boxes around the XCSoar map. The visible set depends on the profile and flight mode. Dashes mean that the calculation has no usable value yet.

| Box | What to compare in the simulator |
| --- | --- |
| **Alt GPS** | GPS altitude. Compare this with the app's MSL reading after allowing for units. |
| **H AGL** | Height above mapped terrain. It can differ substantially from altitude above sea level. |
| **V GND** | Speed over the ground. The app's indicated airspeed is a different measurement. |
| **WP Dist** | Distance to the current target. Watch it decrease on a leg. |
| **WP AltD** | Estimated arrival height relative to the configured arrival margin. It depends on XCSoar's performance and wind assumptions. |
| **GR Avg** | Recent horizontal distance divided by height lost. Read it during a steady glide. |
| **MC MANUAL** | The manually selected MacCready value, an assumed climb rate used for speed-to-fly calculations. It is a setting, separate from measured climb. |

**Try it** · During a simulated glide, watch **WP Dist** and **Alt GPS** together. Pause and compare **Alt GPS** with **H AGL**. Resume and check that the numbers update. Avoid relying on arrival estimates in this prototype. XCSoar's selected plane and polar are separate from the X-Plane model. See the [XCSoar 7.46.1 manuals](https://www.xcsoar.org/docs/) for advanced tasks, InfoBox configuration and analysis.

## Use both mirrors

1. Leave the managed XCSoar window open and unminimized. It may sit behind X-Plane.
2. In **Planner**, select **XCSoar mirror**. Wait for the image to replace the placeholder. Choose **Show controls** to get the side panel back.
3. In **Flight lab**, choose **Panel view**. In X-Plane, inspect the centre display. Open a menu in the separate XCSoar window and check that the menu appears on the mirror. **Forward view** returns the simulator camera to its normal position.

[![Planner and the managed XCSoar window together during a simulator pause](cookbook/mirror.jpg)](cookbook/mirror.jpg)

*This is a working screen capture while GPS data is paused. An image in the mirror proves that capture works. Changing flight data confirms the separate telemetry connection.*

[![The centre display in the JS3 cockpit showing the XCSoar map during a simulator flight](preview/JS3-XCSoar.webp)](JS3-XCSoar.png)

**Check** · Both surfaces are read-only. Make all XCSoar inputs in the actual XCSoar window. If the screen goes blank, restore that window, verify the app launched it and allow a few seconds for a frame.

## Launch the JS3 RES

[![Updated JS3 RES in the climb, with the power display immediately left of XCSoar](RES-cockpit-02.png)](RES-cockpit-02.png)

| Stowed · DIAL selected at idle | Extended · DIAL requesting 50% power |
| --- | --- |
| [![Orange mast toggle above the display and dial at zero](RES-dial-standby.png)](RES-dial-standby.png) | [![Switch raised and dial halfway round with RPM and kW readings](RES-dial-powered.png)](RES-dial-powered.png) |

*The two close-ups render the 0.3.1 cockpit geometry with illustrative telemetry. The wider photographs of the simulator show the earlier panel layout.*

**Reading the 0.4.3 panel** · [Full panel](preview/JS3-043-panel.png) · [Power display](preview/JS3-043-encoder.png) · [Computer keys](preview/JS3-043-keys.png)

[![Total-energy dial under glass with a sample climb indication](preview/JS3-043-vario.png)](preview/JS3-043-vario.png)

These are Blender renders with sample readings. On the upper right, the pointer moves up from the left-hand zero into the cyan sector for climb and down into amber for sink. It stops at 5 m/s in either direction. Read the signed number for stronger rates. ALT is altitude in metres. The three side keys are decorative. Use the VARIO AUDIO switch above the instrument for sound. Below the central screen, PAGE changes the built-in page and XCSOAR opens the flight computer. GLIDE above the screen prepares a neutral glide.

This exercise uses the **Windows simulator prototype**. The power display and switch sequence are simplified. Several cockpit buttons are decorative. Keep the practice assistance off for the motor exercise.

1. Open **Flight lab** and choose **JS3 RES · Electric → Adelaide · YPAD → Runway**. Choose **Few clouds** and **Native thermals → Off**. Put the simulated throttle at idle. Choose **Start flight** and confirm replacement when ready. Flight lab requests an engines-running start for the RES.
2. Confirm that the dark strip changes to `JS3_RES.acf`. Look for the mast percentage, battery percentage, power in kW and controller state. Choose **Panel view**. Resume the simulator so the mechanism can move.
3. Click the **red master guard** on the lower left of the panel for master power, or press **RES master** in Flight lab. Wait for **Self test → Standby**. Use one control surface per action. Pressing both can toggle the same switch twice.
4. Choose **AXIS** for the joystick or click the **AXIS** key left of the rotary knob to switch to **DIAL**. The key displays the selected input. DIAL starts at zero and ignores the throttle lever. If a hardware axis causes **Set idle** while the mast is down, click **AXIS** after self-test to regain idle on the panel. Check **0%** and **Standby**, then click the orange **EXT / RET** toggle above the power display just left of XCSoar or **Extend / retract** in Flight lab. Watch for **Extending → Ready**. The mast takes about six seconds of simulation time to extend.
5. For a runway exercise, check the simulated controls. The project's test run used the fifth flap position, stowed airbrakes and released wheel brake. At **Ready**, scroll over the knob under the display, or click its left half to reduce power and right half to increase it. Each step is 5%. The pointer moves and the percentage changes. Watch for **MOTOR** in the cockpit, **Running** in Flight lab and rising RPM and kW. The dial requests power. RPM varies with propeller load. The mast rises behind the pilot, visible in an external view.
6. When you want to glide, return the active input to 0%. To switch back to hardware, set the physical throttle to idle as well and click **DIAL**. Confirm **AXIS**. Command **Extend / retract** once. Allow the blades to align and the mast to retract. Wait for **Standby** and 0% mast before switching the master off. Confirm the power indication has returned to zero.

[![Flight lab configured for an electric runway start while the current flight is still the pure JS3](cookbook/runway.jpg)](cookbook/runway.jpg)

*This picture is before pressing Start flight. The dark strip still says JS3.acf. Changing the dropdown alone cannot deploy a motor on the pure glider.*

| Find the power display | Confirm deployment outside |
| --- | --- |
| [![RES cockpit on the runway with the electric display at lower left](cookbook/ready.webp)](JS3-RES-Ready.png) | [![The JS3 RES climbing with its propeller extended in the simulator](preview/JS3-RES-launch.webp)](JS3-RES-launch.png) |

**Check** · If the mast stays still, verify the RES filename, master state, completed self-test, idle throttle and unpaused simulator. Check for a hardware axis still commanding power. You can bind `soaringlab/res/master`, `soaringlab/res/pylon`, `soaringlab/res/source`, `soaringlab/res/power_up` and `soaringlab/res/power_down`. The 0.4.3 HV bar shows simulated battery charge, with RPM and kW on separate lines. Earlier images show the old duplicated bars. The prototype estimates battery temperature and power limiting. Charging and separate pack management remain open.

## Replay a climb

1. Choose **Flight replay**. The supplied recording is **First climb**, a 15-minute ASK 21 simulation. It works with X-Plane closed. It is independent of your current JS3 flight.
2. Click **Play**. The orange cursor moves through the altitude graph. Watch altitude, airspeed, climb and bank together.
3. Set playback to **8×** or **16×** to find the climb. Use **Pause** and drag the position slider back to the start of the rise. Choose **1×** to study the change in bank and climb.
4. Move the slider near the highest point. Compare the climb reading before and after it. The restart button returns to zero. Available speeds range from 1× to 32×.

[![First climb replay with four metrics, an altitude trace, position slider, restart and playback speed](cookbook/replay.webp)](cookbook/replay.webp)

**Check** · The graph, clock and four values move together. The recording does not control X-Plane, record your session or replay your task into XCSoar.

## Manage files and updates

### Maintain the aircraft

Close X-Plane before applying any changes. Open **Hangar → Install & manage** and choose the intended simulator. The choices depend on the scan result.

| Control | When to use it |
| --- | --- |
| **Close** | Finish a verification without changing the aircraft. |
| **Repair / update** | Compare versions first. An older app can replace a newer standalone aircraft. Restore missing or changed bundled files or install the revision packaged with the app. Extra liveries and preferences carry over. Changes inside bundled textures remain in the saved previous folder. |
| **Show backups** | Open `Output/Soaring Lab/backups` under the X-Plane root when a backup exists. |
| **Restore latest** | Bring back the complete most recent saved folder, including preferences. The current folder is backed up if present. Verify again afterwards. |
| **Remove** | Move the complete installed JS3 folder to the backup area. Both variants disappear from the simulator list. The desktop app remains installed. |
| **Export copy** in Hangar | Choose a parent directory with no existing `JS3` child. The app creates a fresh copy of its bundled aircraft there. |
| **Files** in Hangar | Inspect the app's bundled aircraft folder. To check the simulator copy, use the path in the installation manager. |

Keep a separate copy of custom artwork before updating. To uninstall the whole package, remove the aircraft first if desired, close XCSoar and Soaring Lab, then use Windows **Installed apps** to uninstall Soaring Lab. Keep the simulator backups and XCSoar data until you have verified what you want to retain.

### Check software versions

[![Updates dialog with separate Soaring Lab and XCSoar checks](cookbook/updates.webp)](cookbook/updates.webp)

1. Click the circular arrows in the **top header**, beside XCSoar. The similar arrow inside the Hangar image only resets the camera.
2. **Check Soaring Lab** checks stable public releases for the owner/repository shown. Leave `gustavorubim/soaring-lab` for this project. A successful check remembers the chosen repository. **Open release** takes you to the download page. Install the new app, then rescan the aircraft for **Repair / update**.
3. **No public stable release found** can occur even when automated builds passed. Use the [workflow artifacts](https://github.com/gustavorubim/soaring-lab/actions/workflows/desktop.yml) for development builds.
4. Before changing XCSoar versions, close XCSoar normally and back up `%LOCALAPPDATA%\SoaringLab\XCSoarData`, including the profiles, maps and tasks.
5. Select **Check XCSoar**. On Windows, if a newer release is available, choose **Upgrade → Install**. The app verifies the release digest and stages the portable build. Reopen XCSoar, check its map and repeat the connection test. On other platforms use **Open release** and manage the local installation separately.
6. To roll back on Windows, close XCSoar, select **Restore bundled** and reopen it. This switches executables. Changes a newer version made to your data can survive the rollback.

## Try a local XCSoar build

Use this recipe for testing a change before contributing it upstream.

1. Run the standard managed XCSoar once. Use the Adelaide air start and record the expected behaviour of the feature you are testing. Note the XCSoar version, task name, units and native thermal setting.
2. Close XCSoar normally and back up the simulator data directory. Leave Soaring Lab running.
3. Open **Flight lab**, scroll below **Lift display** to **XCSoar development** and choose **Run local build…**. Select your trusted `XCSoar.exe` with its runtime dependencies alongside it. See [the upstream project](https://github.com/XCSoar/XCSoar) for source and build instructions.
4. Check the same map, target and devices. If testing the input feed, open **Config → Devices → Monitor** on device A during a running flight. Look for GPGGA, GPRMC and LXWP0 messages. They carry position and time, movement, true airspeed, pressure altitude and total energy.
5. Repeat the same exercise. Compare the behaviour in the XCSoar window first, then the Planner mirror and cockpit. Keep the test conditions the same. Record the smallest steps that reproduce a difference.
6. Close the test client. The local selection applies to one launch. **Open XCSoar** starts your standard managed version again, including any upgrade selected in Updates.

[![Run local build under XCSoar development at the bottom of Flight lab](cookbook/local-build.jpg)](cookbook/local-build.jpg)

**Check** · If new behaviour appears in the real XCSoar window but neither mirror, investigate capture. If device A shows no messages during a running flight, check the simulator connection before changing your XCSoar code. Both versions use the same isolated simulator data directory.

## End a session

1. Save any route you want to reuse before replacing the draft. Planner saves the current draft per region automatically.
2. Stop task tracking if active. Choose **Training lift → Off** before closing the desktop app if you want the simulator assistance and markers removed. The aircraft plugin can keep running after the app exits.
3. Close XCSoar normally. If Soaring Lab warns that XCSoar is still open, choose **Keep open**, finish in XCSoar, then close Soaring Lab.
4. Close X-Plane before any aircraft maintenance. Next time, place the new field before opening XCSoar. Saved routes keep their old coordinates, so check the alignment before flying the loop again.

## Verification and troubleshooting

### Check the full setup

- [ ] **Hangar** shows both variants and the aircraft manager reports verified files.
- [ ] **Flight lab** shows `JS3.acf` or `JS3_RES.acf`. Speed and altitude respond when the sim runs.
- [ ] **Free flight** shows the aircraft plus several cores after choosing Markers and unpausing. Selecting a nearby core gives a bearing.
- [ ] **Task** shows a closed practice loop. Switching back to Free flight hides the orange route and leaves the field.
- [ ] **XCSoar** shows a moving position with simulator time advancing. A saved task appears under **Manage → Browse**.
- [ ] **Mirrors** show the same menu you open in the managed XCSoar window.
- [ ] **Flight replay** plays the offline sample even when X-Plane is closed.

### If a check fails

| What you see | What to try first |
| --- | --- |
| No simulator suggested | Use **Browse…** and select the directory with the executable, `Aircraft` and `Resources`. Check for multiple simulator installations. |
| Unrecognized JS3 folder | The manager leaves it untouched. Inspect and back up that folder separately before deciding whether to move it. Avoid overwriting a different project. |
| Missing or changed files | Close X-Plane, protect custom edits, choose **Repair / update** and rescan. Check for a double-nested `JS3` directory. |
| **Waiting for X-Plane** | Run X-Plane locally and load a flight. Check that its local Web API v3 is accessible on port 8086. See `Log.txt` in the X-Plane root for loading errors. |
| **Load JS3** or disabled controls | Confirm the live aircraft filename, platform and installation path. Verify files and check the aircraft plugins loaded. Selecting a variant in Hangar does not load it. |
| No thermals or only one | Select **Markers**, enable **Practice thermals** and resume briefly. Check the right region. If needed, **Place regional field** with the latest Windows plugin. Recheck after a flight reset. |
| Map shows rings but no extra energy | **Markers** is visual only. Check [Assist limits](#find-lift-in-free-flight), altitude and motor power. A gain in TE can still accompany a descent. |
| Grid, no terrain or no shading | Get the supported map, then try the Aosta wind exercise. If the official map checksum changed, use an updated app with a verified map. Calm wind or unknown stability can suppress layers. |
| XCSoar map blank or wrong country | Select the correct **Map database** in XCSoar. If the map was just downloaded, relaunch the managed client. |
| **GPS not connected**, blank values or **No data** | Resume simulation. Check **XCSoar · Connected** and device A. Close the client and reopen it through Soaring Lab if necessary. Avoid copying the example TCP port. |
| Old or missing SL-L labels | Verify the field, select the correct site file, restart XCSoar through Soaring Lab and zoom closer. Only the circuit anchors are copied at launch. |
| Export button missing or route rejected | Choose **Task → Show controls** if needed and scroll down. Check names, total rows and consecutive spacing. You need at least two points. |
| Task visible in Planner but absent from XCSoar | Use **Save to XCSoar → Save task**, then load the timestamped file from the managed client's **Task Manager → Manage → Browse**. |
| Route will not advance | Check **Track task**, resume X-Plane, return to Task mode and enter then exit the start cylinder. Check which app is showing the stalled target. |
| **No frame received** or standby screen | Check avionics power and press **Plugins → JS3 flight computer → Open XCSoar**. Keep the window unminimized. For the Planner mirror, start XCSoar from the desktop app. The Hangar preview uses a static panel. |

[Return to the recipe list](#choose-a-recipe) · [Project overview](../README.md) · [Platform notes](packaging.md) · [XCSoar manuals](https://www.xcsoar.org/docs/)

*Screenshots show simulated flights and the project’s Windows test profile. Maps use [XCSoar regional data](https://www.xcsoar.org/download/maps/) and [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright).*
