# Spool holder

A 3D-printed filament spool holder for 3030 aluminium extrusion. The spool hangs by its bore on two cones, which turn on ball bearings around a fixed M5 axle. A ring on the outer end of each cone keeps the spool from sliding off.

![Spool holder with a spool](doc/images/assembly-with-spool.png)

![Spool holder without a spool](doc/images/assembly.png)

## Spool size

| | |
|---|---|
| Bore | more than 48 mm, to pass over the rings |
| Width | up to 66 mm |

The modelled spool is 200 mm in diameter and 60 mm wide, with a 60 mm bore.

## Bill of materials

### Printed parts

| Qty | Part | File |
|---|---|---|
| 2 | Centering cone | [`stl/CenteringCone.stl`](stl/CenteringCone.stl) |
| 1 | Spacer | [`stl/Spacer.stl`](stl/Spacer.stl) |
| 1 | Mount | [`stl/Mount.stl`](stl/Mount.stl) |

### Hardware

| Qty | Part | Size | Use |
|---|---|---|---|
| 4 | Ball bearing 695ZZ | 5 × 13 × 4 mm | Two in each cone |
| 1 | M5 cap head screw (ISO 4762) | M5×60 (65 mm with head) | Axle, mount side |
| 1 | M5 cap head screw (ISO 4762) | M5×35 (40 mm with head) | Axle, free side |
| 2 | M5 heat-set insert | 6.8 mm outer diameter, 10 mm long | One in each end of the spacer |
| 3 | Metal M5 washer | 5 × 7 × 1 mm | Between cones, spacer and mount |
| 2 | M6 cap head screw (ISO 4762) | M6×10 | Mount to extrusion |
| 2 | M6 T-nut for 3030 extrusion | 8 mm slot, 15.5 mm long | Mount to extrusion |

The washers must be no wider than 7 mm, so that they touch only the inner rings of the bearings. The M6 length depends on the T-nuts and the slot depth: the tip reaches 6.4 mm into the slot with M6×10.

Tools: 4 mm and 5 mm hex keys, and a soldering iron for the inserts.

## Documentation

- [Printing](doc/printing.md): orientation of each part
- [Assembly](doc/assembly.md): step-by-step build
- [Design](doc/design.md): how it works, main dimensions and editing the model

## Files

- `spool-holder.FCStd`: FreeCAD 1.1 model with all parts and the assembly
- `stl/`: printed parts
- `doc/`: documentation and images
