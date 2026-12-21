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
| | Ring | 48 mm diameter, 1.8 mm thick |
| | Bearing pockets | 13.2 mm diameter, 4 mm deep |
| | Axle hole | 9 mm |
| Spacer | Outer diameter × length | 30 × 20 mm |
| | Bore | 6.8 mm |
| `Mount3030` | Size, without the key | 82 × 30 × 29 mm |
| | Axle hole | 5.3 mm (ISO M5, fine fit) |
| | M6 hole spacing | 56 mm |
| | Key | 34 × 7.7 × 2 mm |
| `Mount2020` | Size, without the key | 82 × 20 × 29 mm |
| | Axle hole | 5.3 mm (ISO M5, fine fit) |
| | M5 hole spacing | 56 mm |
| | Wing thickness | 10.5 mm |
| | Key | 34 × 5.7 × 2 mm |
| Assembly | Distance between the rings | 64.4 mm |

## Editing the model

`spool-holder.FCStd` is the source of truth. The parts are parametric PartDesign bodies, linked into two assemblies, `Assembly3030` and `Assembly2020` (hidden by default). Both share the part bodies but have their own links and joints, so repeat any change of position in both.

- **Printed:** `CenteringCone`, `Spacer`, `Mount3030`, `Mount2020`
- **Reference only:** `Spool`, `bearing`, `Washer`, `HeatInsert`, `ScrewMount M5x60`, `ScrewFree M5x35`, `Screw M6x10`, `Screw M5x10`, `Extrusion3030`, `Extrusion2020`

The slots of `Extrusion3030` and `Extrusion2020` use typical dimensions, apart from their 8 mm and 6 mm openings. `Extrusion2020` is a T-slot profile. Measure your own extrusion before relying on the slot depth. The wings of `Mount2020` keep the M5×10 tips clear of slots at least 5.5 mm deep.

The placement of each printed body puts it in print orientation, resting on Z = 0. The assembly links ignore it. After changing a printed part, check that it still rests on Z = 0 and export its body to `stl/` again.
