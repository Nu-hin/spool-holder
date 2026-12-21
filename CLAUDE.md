# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A 3D-printed filament spool holder for 3D printers, modelled in FreeCAD. The spool hangs by its bore on two mirrored cones, which turn on bearings around a fixed M5 axle. One mount holds the axle on a 3030 or 2020 aluminium extrusion.

Printed parts (one body each; `Spool` is a reference model only):

- `CenteringCone` (2 pcs): holds two 695ZZ bearings (5 × 13 × 4 mm). Print it wide end down; the sacrificial layer above the wide-end bearing pocket is punched out after printing.
- `Spacer`: fixed cylinder between the cones, with an M5 heat insert (6.8 mm OD, 10 mm long) in each end.
- `Mount3030`: fixed to the extrusion with two M6 screws and T-nuts. The key on its underside sits in the 8 mm extrusion slot and leaves at least 16 mm free at each T-nut. Print it on its side, with the 45° slope on the key facing down.
- `Mount2020`: alternative to `Mount3030` for 2020 T-slot and V-slot extrusion with a 6 mm slot, fixed with two M5×10 screws and T-nuts. An independent copy of the `Mount3030` features, so shared changes go into both. Its 10.5 mm wings keep the screw tips clear of a 5.5 mm deep slot. Same print orientation.

`Assembly3030` and `Assembly2020` link the same part bodies but have separate links and joints; position changes go into both. After resizing a part, check that joined parts followed: the Assembly joints cache positions.

Other hardware:

- M5 cap head screws, lengths including the head: 65 mm on the mount side, 40 mm on the free side.
- Three 1 mm metal M5 spacers: one between each cone and `Spacer`, one between a cone and the mount. They touch only the bearings' inner rings.

## Workflow

The user models in the FreeCAD GUI, and the `.FCStd` file is the source of truth. Use headless scripts to inspect, check and export it.

Before writing to an `.FCStd`:

- Make sure the user has closed it in the GUI; otherwise their next save overwrites the change.
- Saving headlessly drops the GUI view data (visibility, colours, camera). Save to a copy unless the user agrees to this.

## Running FreeCAD headlessly

FreeCAD 1.1.4 is installed as a flatpak; there is no `freecad` on `PATH`.

```bash
flatpak run --env=MODEL="$PWD/<model>.FCStd" --command=FreeCADCmd org.freecad.FreeCAD "$PWD/<script>.py" </dev/null
```

- **The exit code is 0 even when the script fails**, and the traceback is hidden. Look for `Exception while processing file` in the output.
- Scripts are imported as modules, so `if __name__ == "__main__":` blocks never run.
- Without `</dev/null`, FreeCADCmd stays in an interactive console after the script.
- The sandbox sees the home directory but not the host's `/tmp`. Add `--filesystem=<dir>` to use files there.
- Pass parameters with `--env=NAME=value`.

Check and export all bodies to STL:

```python
import os, FreeCAD, MeshPart

doc = FreeCAD.openDocument(os.environ["MODEL"])
doc.recompute()
for o in doc.Objects:
    if "Up-to-date" not in o.State:
        print("CHECK", o.Label, o.State)
for b in doc.findObjects("PartDesign::Body"):
    print(b.Label, "valid:", b.Shape.isValid(), b.Shape.BoundBox)
    mesh = MeshPart.meshFromShape(Shape=b.Shape, LinearDeflection=0.05, AngularDeflection=0.2)
    mesh.write(os.path.join(os.path.dirname(doc.FileName), b.Label + ".stl"))
```
