# Alpine Ember · JS3 prototype

The editable source for the 18 m exterior is a set of procedural surfaces in
`build.py` and the texture atlas in `paint.py`. The shipped aircraft reads the
compiled objects and PNGs directly. No modeling tools or Python runtime are
required to display them.

## Rebuild

Run `python aircraft/exterior/build.py` at the repository root with NumPy and
Pillow installed. The reference build used NumPy 2.5.5, Pillow 13.0.0 and
Windows Bahnschrift. Set `JS3_TYPEFACE` to a local TrueType font to change the
lettering. Typefaces are rasterized during generation. No font binaries ship.

The build writes only the six `exterior*` assets in `aircraft/JS3/objects`.
It checks normals, clockwise front faces, bounds, triangle indices, finite
coordinates and UVs. The glass uses separate inward and outward faces and a
low-opacity tint with `BLEND_GLASS`. In X-Plane's material map red and green
encode tangent-space relief, blue controls metalness and alpha controls gloss.
The atlas includes a composite weave, brushed hardware and inset wing caps.

## Editing

- Coordinates are metres from the nose, +X starboard, +Y up and +Z aft.
  `PROFILE` contains hull, sill and canopy sections. `WING`, `STAB` and `FIN`
  are the visual surface stations. Coordinate changes with the flight model
  and cockpit, especially the pilot viewpoint and canopy hinge.
- For paint variants adjust `WHITE`, `INK`, `RED`, `ID` and the paths in
  `paint.py`. Port and starboard boom lettering read separately. The lower
  port wing carries a second registration.
- The base pose has a closed canopy and stowed main wheel. X-Plane drives the
  canopy, yaw string, wheels, main wheel doors, flaps, ailerons, double
  airbrakes, elevator and rudder via OBJ8 transforms.

## Reference and limits

Scale and configuration follow the [JS-MD 3 technical
description](https://www.easa.europa.eu/en/downloads/22592/en#page=11)
and [18 m three-view dimensions](https://storage.e.jimdo.com/file/fa3a988a-c54b-4a62-be5d-4b57360bc96c/JS-MD%25203%2520Aircraft%2520Flight%2520Manual.pdf#page=15).
The skin, winglet transitions, wheel assemblies, airfoil contours, stations,
hinges and coatings are original approximations for the simulator. The
registration and graphics are illustrative. No third-party aircraft meshes,
manufacturer liveries or cockpit photos are bundled.

## Wing and boom alignment

The front and side elevations in JS-MD 3 AFM figure 1.6-2 put the wing
shoulder near the upper sixth of the canopy-to-keel envelope. The drawing is
a raster scan. Its line thickness and slight differences between projections
make the following design stations approximate. Distances are metres.

| Spanwise X | Leading edge Y | Leading edge Z |
|---:|---:|---:|
| 0.0 | 0.408 | 2.080 |
| 3.0 | 0.488 | 2.100 |
| 6.0 | 0.630 | 2.235 |
| 7.5 | 0.815 | 2.355 |
| 8.8 | 1.145 | 2.535 |
| 9.0 | 1.550 | 2.945 |

The 0.555 m crown and −0.333 m keel put the 0.408 m leading edge 16.6%
below the crown. The elevated spine tapers into the boom and the tailplane
root is at 1.420 m. The canopy terminates just forward of the wing shoulder.
The [RES](RES.md) hub and its moving assembly share the new spine datum.

The preview and static mesh tests cover the neutral pose. Validate specular
response, translucency, animated deflections, wheel deployment and clearances
under X-Plane lighting in the simulator. This prototype has rigid wings and
a single detail level. Flex, load-dependent tyre compression, a detailed
wheel well and distance-specific meshes remain future refinements.
