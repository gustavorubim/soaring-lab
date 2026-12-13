# JS3 RES visual assembly

Run `python aircraft/exterior/res.py` with the dependencies in the
[exterior build guide](README.md). The generated `res.obj`, `res.png`
and `res_NML.png` attach at the same datum as the original fuselage.

The [manufacturer's description](https://jonker-sailplanes.com/propulsion-systems/)
specifies the two-blade 1.2 m carbon-fibre propeller. The [RES technical
brochure](https://storage.e.jimdo.com/file/071e13c3-ff95-4c4e-b9d1-50fa3aeeac2d/JS3%2520RES%2520TECHNICAL%2520BROCHURE_2023.pdf#page=6)
describes the door sequencing and propeller alignment. The pylon, spinner,
twist distribution, motor vents, finish, fittings and animation timing are
artist estimates. The bay is a curved dark overlay on the shared fuselage.
It simulates depth during transit without cutting the pure glider's shell.

The deployed hub is at (0, 1.30, 2.75) metres. The lower tip is at 0.70 m
when stopped upright. The fuselage crown at this station is 0.475 m and the
door skin adds 5 mm, giving approximately 0.22 m of geometric clearance.
The base mesh shows a stopped
vertical propeller. The plugin supplies `soaringlab/res/deployment` from zero
to one. Doors open before the pylon rotates and close again at both endpoints.
`soaringlab/res/angle` rotates the solid blades in degrees. A static preview
does not test high-RPM visual aliasing or dynamic clearances.
