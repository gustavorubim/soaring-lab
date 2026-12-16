# Rapture prototype cockpit

The supplied cockpit photographs guided the gray panel, deep matte glare shield, switch groups, instrument positions and pedestal. [JS3-18](https://wingsandwheels.com/jonker-sailplanes-js3-18990176895.html) and [JS3 RES](https://www.flugzeugmarkt.de/motorsegler/jonker-sailplanes/js3-res/kaufen-3495.html) references informed the central computer and instrument selection. This is an original simulator interpretation. The dimensions have not been surveyed against a particular airframe. The eye is 1.54 m aft of the nose at 0.38 m above its datum. The panel tilts back 18° from vertical and opens with the canopy.

The upper left instrument shows indicated speed in km/h. The far right altimeter indicates altitude in metres. One turn of the long white altitude hand is 1,000 m. One turn of the shorter orange hand is 10,000 m. The small QNH dial to the left of the radio stack reads hPa relative to 1,000. Four additional displays sit inside the three round cases and the rectangular case flanking the central navigation screen. Their electronic faces and any mouse interactions belong to each aircraft's display object.

The COM display shows active COM1 frequency above standby. The XPDR display follows the transponder digits. The displays darken when avionics are switched off. The first busbar switch and avionics toggle follow simulator battery and avionics state. Both variants share the panel shell and registration. The RES variant adds a guarded master and a power display immediately left of XCSoar. The switch above the display commands mast extension or retraction. The [new motor display](../../docs/preview/JS3-043-encoder.png) shows the single simulated battery, RPM and power. See the [earlier climb screenshot](../../docs/RES-cockpit-02.png). The eight breakers and small green indicator lenses are visual details. The placards contain a speed-unit conversion table and equipment reminder. The colored sectors are illustrative and should not be used as reference limits.

The active display surface in `JS3_cockpit.obj` measures 120 × 180 mm. Its center is (0, 0.185, 1.009) m in nose-referenced X-Plane object coordinates. It uses the full 1024 × 1024 RGB cockpit texture with UV origin at bottom left. Resample a 2:3 portrait source to the entire square texture so the physical quadrilateral restores its aspect ratio. The static interior includes a dark inset for use without the dynamic display. The bezel keys and encoder knobs are decorative.

The blue lever follows the airbrake, the small green lever follows trim and the black handles follow the flaps and landing gear. Use X-Plane keyboard or joystick assignments for those controls. The yellow release handle and the buttons on the grip are cosmetic. The unanimated preview pose shows sample readings. The [OBJ8 animation commands](https://developer.x-plane.com/article/obj8-file-format-specification/) drive the actual readings in the simulator.

## Rebuild from the repository root

The checked-in assets are ready to package. Rebuilding on Windows uses Python, NumPy and Pillow plus Arial Bold, Bold Italic and Narrow Bold from the local Windows fonts folder. Font files are not distributed. Tested with Python 3.12, NumPy 2.5.5 and Pillow 13.

```powershell
python -B aircraft/cockpit/build.py
python -B aircraft/res/display.py
python -B aircraft/cockpit/test_cockpit.py -v
```

`build.py` writes `cockpit.obj` and the 4096 × 4096 albedo, normal and emissive PNGs in `aircraft/JS3/objects`. The lower half is a continuous 4096 × 2048 fascia. The airspeed and altitude scales each have a 1024 × 1024 tile. The common build writes the base navigation quad to `aircraft/cockpit/surface.obj`, leaves both variant-specific root display objects intact and initializes missing standby textures. Run the display generator after it when refreshing the electronic faces.

`materials.py` generates warped-cell upholstery grain, embossed grip surfaces, brushed metal and contact wear. Individual stitch meshes follow the seat, side pads and handles. Red and green in the normal map encode tangent-space XY, blue controls metalness and alpha controls gloss.

`cockpit_glass.obj` provides four convex gauge covers with a 0.35 mm crown and four flat covers including the portrait screen. Each lens uses a low-opacity, nonmetallic [BLEND_GLASS](https://developer.x-plane.com/article/obj8-file-format-specification/) material to retain highlights as the viewer moves. Mount it after the opaque interior and before canopy glass.

## Electronic instruments

The [variometer](../../docs/preview/JS3-043-vario.png) reads total energy from X-Plane. The pointer rotates continuously over a 270-degree scale, saturating at plus or minus 5 m/s. The number retains the wider range of the existing plugin. The heading pointer shares the same geometry generator. The generator tiles the circular face around the digit windows, keeping their surfaces coplanar. The round unit's side keys are decorative.

Regenerate with `python aircraft/cockpit/build.py` followed by `python aircraft/res/display.py` and `python aircraft/cockpit/test_cockpit.py`. Pass `open review vario panel keys encoder save` to the studio script for the Blender review views. See [hardware and reuse notes](../../docs/REPOSITORY-REVIEW.md#cockpit-references-and-reuse).

## Inspect the RES master

In Soaring Lab, select **Hangar → RES · Self-launch → Cockpit → Master close-up**. Drag to pan and scroll to zoom. Reset returns the camera to the selected view. This static inspection view does not operate switches in X-Plane.

In the simulator the RES master command drives both the metal lever and the hinged cover. The guard opens 102° around the pivot and the lever tilts between its detents. The spring, hinge barrels, rolled skirt and four grip ribs are modeled. This is a simulator design informed by [JS3 RES panel references](https://www.md-flugzeugbau.de/images/manuals/md11-afm-00-001-i01-r01_js-md-3-res-powered-aircraft-flight-manual_signed.pdf#page=116). The exact switch assembly is an artistic interpretation.

For offline review, use Python 3.11 with `bpy==4.5.3` installed in a separate environment. These commands load the exported OBJ8 geometry, simulate instrument readings and pack two static Blender scenes in `dist/cockpit`.

```powershell
python aircraft/cockpit/studio.py master save
python aircraft/cockpit/studio.py open master encoder panel save
```

Add `draft` for a quick half-resolution render. The center display uses the cookbook XCSoar screenshot. Lighting and glass in Cycles approximate the simulator. The mesh and material generators remain the source for the flyable aircraft.

The tests use Python's standard library. Set `XPLANE_ROOT` to override the default `C:\X-Plane 12` dataref catalog lookup. They check atlas metadata, normals, winding, triangle coverage, animation group balance, dataref spelling and hand calibration from the exported vertices. Live checks still need to cover operation during a flight, nighttime instrument visibility, canopy reflections, control travel and the pilot's default field of view.
