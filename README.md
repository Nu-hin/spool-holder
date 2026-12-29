# Spool holder

A 3D-printed filament spool holder for 3030 or 2020 aluminium extrusion. The spool hangs by its bore on a hub made of two identical halves, which turns on two ball bearings around a fixed M5 threaded rod. Each half is a cone with a ring on its outer end, which keeps the spool from sliding off.

Also on [Printables](https://www.printables.com/model/1969559-super-smooth-ball-bearing-spool-holder-for-3030-20).

| 3030 | 2020 |
|---|---|
| ![On 3030 extrusion with a spool](doc/images/assembly-with-spool.jpg) | ![On 2020 extrusion with a spool](doc/images/assembly-2020-with-spool.jpg) |
| ![On 3030 extrusion without a spool](doc/images/assembly.jpg) | ![On 2020 extrusion without a spool](doc/images/assembly-2020.jpg) |

## Spool size

| | |
|---|---|
| Bore | more than 48 mm, to pass over the rings |
| Width | up to 69 mm |

The modelled spool is 200 mm in diameter and 60 mm wide, with a 60 mm bore.

## Bill of materials

### Printed parts

| Qty | Part | File |
|---|---|---|
| 2 | Spool half | [`stl/SpoolHalf.stl`](stl/SpoolHalf.stl) |
| 1 | Mount for 3030 extrusion, or | [`stl/Mount3030.stl`](stl/Mount3030.stl) |
| | mount for 2020 extrusion | [`stl/Mount2020.stl`](stl/Mount2020.stl) |

### Hardware

| Qty | Part | Size | Use |
|---|---|---|---|
| 2 | Ball bearing 695ZZ | 5 × 13 × 4 mm | One in each spool half |
| 1 | M5 threaded rod (DIN 976) | 110 mm | Axle |
| 1 | M5 hex nut (ISO 4032) | 8 mm across flats, 4.7 mm thick | In the nut trap of the mount |
| 1 | M5 nylon-insert lock nut (ISO 10511) | 8 mm across flats, 5 mm thick | Free end of the axle |
| 2 | Metal M5 washer | 5 × 7 × 1 mm | Between the bearings and the mount and lock nut |
| 2 | M6 cap head screw (ISO 4762) | M6×10 | `Mount3030` to extrusion |
| 2 | M6 T-nut for 3030 extrusion | 8 mm slot, 15.5 mm long | `Mount3030` to extrusion |
| 2 | M5 cap head screw (ISO 4762) | M5×10 | `Mount2020` to extrusion |
| 2 | M5 T-nut for 2020 extrusion | 6 mm slot, up to 22 mm long | `Mount2020` to extrusion |

The washers must be no wider than 7 mm, so that they touch only the inner rings of the bearings. Only one pair of mounting screws and T-nuts is needed, to match the mount. Their length depends on the T-nuts and the slot depth: the tip reaches 6.4 mm into the slot with M6×10 on `Mount3030`, and 4.9 mm with M5×10 on `Mount2020`.

`Mount2020` fits 2020 profiles with a 6 mm slot, both T-slot (Voron 2.4 and Trident) and V-slot (top bar of the Creality Ender 3 Pro).

## Documentation

- [Printing](doc/printing.md): orientation of each part
- [Assembly](doc/assembly.md): step-by-step build
- [Design](doc/design.md): how it works, main dimensions and editing the model

## Files

- `spool-holder.FCStd`: FreeCAD 26.3 model with all parts and an assembly for each mount
- `stl/`: printed parts
- `doc/`: documentation and images
- `render/`: scripts for the photorealistic images, using FreeCAD and Blender
- `LICENSE`: licence text

## Licence

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/): you may use, change, share and sell this work, as long as you credit Nikita Chernukhin.

The licence does not cover the imported reference model of the ball bearing in `spool-holder.FCStd`.
