# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A 3D-printed filament spool holder for 3D printers, modelled in FreeCAD. The spool stands freely on 4 GT2 smooth idlers (20T size, 5 mm bore), which carry its weight and let it turn.

Idler outer diameter, width and flange size vary by vendor: ask the user for measured values.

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
