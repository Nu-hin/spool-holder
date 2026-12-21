# Design

![Section through the axle](images/section.png)

## How it works

- **Fixed parts:** the mount, both M5 screws, the spacer, the washers and the inner rings of the bearings.
- **Turning parts:** the cones and the outer rings of the bearings. Each cone turns on its own two bearings.
- **Axle:** the two M5 screws meet inside the spacer and lock against each other. Their combined length leaves up to 2.4 mm of play along the axle, so that the screws do not squeeze the bearings.
- **Washers:** they keep the cones 1 mm away from the spacer and the mount.
- **Key:** it sits in the slot and aligns the mount with the extrusion. A gap in its middle lets the M5 screw through.

## Main dimensions

| Part | Dimension | Value |
|---|---|---|
| Cone | Small / wide end diameter | 32 / 40 mm |
| | Length, including the ring | 23 mm |
| | Ring | 48 mm diameter, 1 mm thick |
| | Bearing pockets | 13.2 mm diameter, 4 mm deep |
| | Axle hole | 9 mm |
| Spacer | Outer diameter × length | 20 × 20 mm |
| | Bore | 6.8 mm |
| Mount | Size, without the key | 82 × 30 × 29 mm |
| | Axle hole | 5.3 mm (ISO M5, fine fit) |
| | M6 hole spacing | 56 mm |
| | Key | 34 × 7.7 × 2 mm |
| Assembly | Distance between the rings | 66 mm |

## Editing the model

`spool-holder.FCStd` is the source of truth. The parts are parametric PartDesign bodies, linked into one assembly:

- **Printed:** `CenteringCone`, `Spacer`, `Mount`
- **Reference only:** `Spool`, `bearing`, `Washer`, `ScrewMount M5x60`, `ScrewFree M5x35`, `Screw M6x10`, `Extrusion3030`

The slot of `Extrusion3030` uses typical dimensions, apart from its 8 mm opening. Measure your own extrusion before relying on the slot depth.

After changing a printed part, export its body to `stl/` again.
