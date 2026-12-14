# Rapture prototype cockpit

The supplied cockpit photographs guided the gray panel, deep matte glare shield, switch groups, instrument positions and pedestal. [JS3-18](https://wingsandwheels.com/jonker-sailplanes-js3-18990176895.html) and [JS3 RES](https://www.flugzeugmarkt.de/motorsegler/jonker-sailplanes/js3-res/kaufen-3495.html) references informed the central computer and instrument selection. This is an original simulator interpretation. The dimensions have not been surveyed against a particular airframe. The eye is 1.54 m aft of the nose at 0.38 m above its datum. The panel tilts back 18° from vertical and opens with the canopy.

The upper left instrument shows indicated speed in km/h. The far right altimeter indicates altitude in metres. One turn of the long white altitude hand is 1,000 m. One turn of the shorter orange hand is 10,000 m. The small QNH dial to the left of the radio stack reads hPa relative to 1,000. Four additional displays sit inside the three round cases and the rectangular case flanking the central navigation screen. Their electronic faces and any mouse interactions belong to each aircraft's display object.

The COM display shows active COM1 frequency above standby. The XPDR display follows the transponder digits. The displays darken when avionics are switched off. The first busbar switch and avionics toggle follow simulator battery and avionics state. Both variants share the panel shell and registration. The RES variant adds a guarded master and a power display immediately left of XCSoar. The switch above the display commands mast extension or retraction. Its two green bars mirror the same simulated battery. See the [climb screenshot](../../docs/RES-cockpit-02.png). The eight breakers and small green indicator lenses are visual details. The placards contain a speed-unit conversion table and equipment reminder. The colored sectors are illustrative and should not be used as reference limits.

The active display surface in `JS3_cockpit.obj` measures 120 × 180 mm. Its center is (0, 0.185, 1.009) m in nose-referenced X-Plane object coordinates. It uses the full 1024 × 1024 RGB cockpit texture with UV origin at bottom left. Resample a 2:3 portrait source to the entire square texture so the physical quadrilateral restores its aspect ratio. The static interior includes a dark inset for use without the dynamic display. The bezel keys and encoder knobs are decorative.

The blue lever follows the airbrake, the small green lever follows trim and the black handles follow the flaps and landing gear. Use X-Plane keyboard or joystick assignments for those controls. The yellow release handle and the buttons on the grip are cosmetic. The unanimated preview pose shows sample readings. The [OBJ8 animation commands](https://developer.x-plane.com/article/obj8-file-format-specification/) drive the actual readings in the simulator.

## Rebuild from the repository root

The checked-in assets are ready to package. Rebuilding on Windows uses Python, NumPy and Pillow plus Arial Bold, Bold Italic and Narrow Bold from the local Windows fonts folder. Font files are not distributed. Tested with Python 3.12, NumPy 2.5.5 and Pillow 13.

```powershell
python -B aircraft/cockpit/build.py
python -B aircraft/res/display.py
python -B aircraft/cockpit/test_cockpit.py -v
```

`build.py` writes `cockpit.obj` and the 2048 × 4096 albedo, normal and emissive PNGs in `aircraft/JS3/objects`. The common build writes the base navigation quad to `aircraft/cockpit/surface.obj`, leaves both variant-specific root display objects intact and initializes missing standby textures. Run the display generator after it when refreshing the electronic faces.

`materials.py` generates warped-cell upholstery grain, embossed grip surfaces, brushed metal and contact wear. Individual stitch meshes follow the seat, side pads and handles. Red and green in the normal map encode tangent-space XY, blue controls metalness and alpha controls gloss.

`cockpit_glass.obj` provides four convex gauge covers with a 0.35 mm crown, plus three flat display covers. Each lens uses a low-opacity, nonmetallic [BLEND_GLASS](https://developer.x-plane.com/article/obj8-file-format-specification/) material to retain highlights as the viewer moves. Mount it after the opaque interior and before canopy glass. The central navigation screen has no additional glass.

The tests use Python's standard library. Set `XPLANE_ROOT` to override the default `C:\X-Plane 12` dataref catalog lookup. They check atlas metadata, normals, winding, triangle coverage, animation group balance, dataref spelling and hand calibration from the exported vertices. Live checks still need to cover operation during a flight, nighttime instrument visibility, canopy reflections, control travel and the pilot's default field of view.
