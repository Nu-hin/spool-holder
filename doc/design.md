# Design

![Section through the axle](images/section.png)

## How it works

- **Fixed parts:** the mount, the threaded rod, both nuts, the washers and the inner rings of the bearings.
- **Turning parts:** the two spool halves and the outer rings of the bearings. The halves join into one hub, which turns on one bearing at each end, 69 mm apart.
- **Joint:** the halves are the same part. Each has three fingers and three slots, all 60° wide at the joint plane, so one half turned end for end meshes with the other. The finger sides taper by 10°, so the fingers wedge into the slots without side play. The finger tips stop 1 mm short of the slot floors, so the wedge always seats first.
- **Axle:** the rod cuts its own thread through the 4.8 mm axle hole of the mount and screws into the hex nut in the nut trap. The tight hole holds the rod without play, and its friction keeps the rod from turning when the lock nut is tightened. The lock nut on the free end presses the stack together: washer, bearing, both halves, bearing, washer, mount. Tightened just enough to take out the play, it holds the joint closed without loading the bearings.
- **Washers:** they keep the rings 1 mm away from the mount and the lock nut.
- **Key:** it sits in the slot and aligns the mount with the extrusion. The nut trap opens through its middle.

## Main dimensions

| Part | Dimension | Value |
|---|---|---|
| Spool half | Cone, small / wide end diameter | 32 / 40 mm |
| | Cone length, including the ring | 23 mm |
| | Ring | 48 mm diameter, 1.8 mm thick |
| | Length, ring to finger tips | 38.5 mm |
| | Tube | 32 mm outer, 22 mm inner diameter |
| | Bearing pocket | 13.2 mm diameter, 4 mm deep |
| | Lip above the pocket | 10 mm hole, touches only the outer ring |
| | Fingers | 3, 60° wide at the joint plane, sides tapered 10° |
| `Mount3030` | Size, without the key | 82 × 30 × 29 mm |
| | Axle hole | 4.8 mm, 23.6 mm long; the rod cuts its own thread |
| | Nut trap | 8.2 mm across flats, 7.4 mm deep including the key |
| | M6 hole spacing | 56 mm |
| | Key | 34 × 7.7 × 2 mm |
| `Mount2020` | Size, without the key | 82 × 20 × 29 mm |
| | Axle hole | 4.8 mm, 23.6 mm long; the rod cuts its own thread |
| | Nut trap | 8.2 mm across flats, 7.4 mm deep including the key |
| | M5 hole spacing | 56 mm |
| | Wing thickness | 10.5 mm |
| | Key | 34 × 5.7 × 2 mm |
| Assembly | Distance between the rings | 69.4 mm |
| | Rod length used | 109.8 mm: hex nut 4.7, mount 23.6, washers 2 × 1, hub 73, lock nut 5, 1.5 past the lock nut |

## Editing the model

`spool-holder.FCStd` is the source of truth. The printed parts are parametric PartDesign bodies, linked into two assemblies, `Assembly3030` and `Assembly2020` (hidden by default). Both share the part bodies but have their own links and joints, so repeat any change of position in both.

- **Printed:** `SpoolHalf`, `Mount3030`, `Mount2020`
- **Reference only:** `Spool`, `bearing`, `Washer`, `Rod M5x110`, `Nut M5`, `Lock nut M5`, `Screw M6x10`, `Screw M5x10`, `Extrusion3030`, `Extrusion2020`

The rod, nuts and screws are threaded models from the [Fasteners workbench](https://github.com/shaise/FreeCAD_FastenersWB), stored as plain solids. The named constraints in the sketches of `SpoolHalf` hold its dimensions. The finger taper follows `WedgeOffset` in `FingerSlotSketch`.

The slots of `Extrusion3030` and `Extrusion2020` use typical dimensions, apart from their 8 mm and 6 mm openings. `Extrusion2020` is a T-slot profile. Measure your own extrusion before relying on the slot depth. The wings of `Mount2020` keep the M5×10 tips clear of slots at least 5.5 mm deep.

The placement of each printed body puts it in print orientation, resting on Z = 0. The assembly links ignore it. After changing a printed part, check that it still rests on Z = 0 and export its body to `stl/` again.
