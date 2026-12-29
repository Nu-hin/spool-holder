# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A 3D-printed filament spool holder for 3D printers, modelled in FreeCAD. The spool hangs by its bore on a hub of two identical halves, which turns on two bearings around a fixed 110 mm M5 threaded rod. One mount holds the rod on a 3030 or 2020 aluminium extrusion.

Printed parts (one body each; `Spool` and the hardware are reference models only):

- `SpoolHalf` (2 pcs): cone with a ring, and a tube ending in three tapered fingers and slots. One half turned end for end wedges into the other; the finger tips stop 1 mm short of the slot floors so the wedge seats first. Holds one 695ZZ bearing (5 × 13 × 4 mm) in a pocket at the ring end, on a 10 mm lip that touches only the outer ring. Print it ring down; the sacrificial layer over the lip hole is punched out after printing. Its sketches are fully constrained with named dimensions.
- `Mount3030`: fixed to the extrusion with two M6 screws and T-nuts. The key on its underside sits in the 8 mm extrusion slot and leaves at least 16 mm free at each T-nut. A hex nut trap for the rod's M5 nut opens through the key, corner up in print orientation. The 4.8 mm axle hole is undersize so the rod cuts its own thread; its friction stops the rod turning when the lock nut is tightened. Print it on its side, with the 45° slope on the key facing down.
- `Mount2020`: alternative to `Mount3030` for 2020 T-slot and V-slot extrusion with a 6 mm slot, fixed with two M5×10 screws and T-nuts. An independent copy of the `Mount3030` features, so shared changes go into both. Its 10.5 mm wings keep the screw tips clear of a 5.5 mm deep slot. Same print orientation.

`Assembly3030` and `Assembly2020` link the same part bodies but have separate links and joints; position changes go into both. After resizing a part, check that joined parts followed: the Assembly joints cache positions. `RodLink` is grounded; the other parts join it, the mount or a half.

Other hardware, along the rod from the extrusion: M5 hex nut (4.7 mm) on the trap floor, mount (23.6 mm), 1 mm washer, the two halves (73 mm ring to ring), 1 mm washer, M5 nylon-insert lock nut (5 mm). That uses 109.8 mm of the rod, including 1.5 mm past the lock nut. The 7 mm washers touch only the bearings' inner rings.

`Nut M5` (ISO 4032), `Lock nut M5` (ISO 10511), `Rod M5x110` and the ISO 4762 screws are threaded models made with the Fasteners workbench and stored as plain `Part::Feature` solids, so the file opens without it. Each shape is a compound holding one solid, which puts the model in the frame of the part it replaced. To change one, generate the new size with the workbench (installed in the flatpak's `Mod/fasteners`), wrap it the same way, assign it to the existing object's `Shape`, then re-pin the joints that reference it.

## Default state

Always leave the model in this state: only `Assembly3030` visible, its `Spool` link hidden and everything else in it shown, and the camera looking roughly along the axle from the free end at a slight angle, with Z up. Check it before every commit of the `.FCStd`.

MCP screenshots (`include_screenshot`, `get_view`) turn the camera to their named view, so set the camera after the last screenshot and check it with `ActiveView.saveImage` to a path under the home directory.

## Workflow

The user models in the FreeCAD GUI, and the `.FCStd` file is the source of truth. Use headless scripts to inspect, check and export it. When the FreeCAD MCP server is connected, edit the open document in the GUI instead; saving from the GUI keeps the view data.

Setting a joint's `Offset1` or `Offset2` makes the assembly solve, which moves parts. To pin joints to chosen positions, compute every offset first, assign them all, reset the link placements and then solve once.

`printables.com/` holds the Printables listing; git ignores it.

The `Placement` of each printed body puts it in print orientation, resting on Z = 0, so every STL export is ready to print. Set it on new printed parts too, and check it after changing a part's size. The assembly links ignore it.

Its `stl/` files are copies of `stl/` with the quantity in the name, so update both together. After editing `description.md`, regenerate `description.html` with `pandoc -s -f markdown-smart --metadata pagetitle="Description"`.

Before writing to an `.FCStd`:

- Make sure the user has closed it in the GUI; otherwise their next save overwrites the change.
- Saving headlessly drops the GUI view data (visibility, colours, camera). Save to a copy unless the user agrees to this.

## Running FreeCAD headlessly

FreeCAD 26.3 is installed as a flatpak; there is no `freecad` on `PATH`.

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

## Rendering

`render/` makes the photorealistic images with Blender 5.3 (flatpak `org.blender.Blender`) and Cycles on the CPU.

```bash
render/render.sh all                                    # export meshes, render every shot (about 10 min)
render/render.sh export                                 # after a model change
render/render.sh 3030-spool --width 960 --samples 64    # quick draft; overwrites the final unless --out is set
```

- Start full-quality renders only when the user asks, since they take minutes. After a model change, say which images are outdated instead.
- Shots: `3030`, `3030-spool`, `2020`, `2020-spool`, `exploded` (`Assembly3030`), `print` (parts in print orientation). `SHOTS` in `scene.py` sets the layout, backdrop with lights, and camera of each. Images go to `render/out/`, meshes to `render/meshes/`; git ignores both.
- `export.py` reads the saved `.FCStd` and leaves it unchanged. Unsaved GUI changes are not exported.
- `scene.py` assigns materials by part label, so a new or renamed part needs an entry in `material()`; a printed part also needs its print direction in `PRINTED`. Add new parts to `EXPLODED` and `PRINT_BED` too.
- Axes: the axle runs along X with the mount at +X, the extrusion along Y, and up is +Z.
- Layer lines are 0.2 mm, so they are faint at the default 1600 px. Use `--width 2400 --crop X0 Y0 X1 Y1` to check them.
- The JPEGs in `doc/images/` are renders at quality 90: `exploded` is `exploded`, `print-orientation` is `print`. The README shows `assembly` (`3030`), `assembly-with-spool` (`3030-spool`), `assembly-2020` (`2020`) and `assembly-2020-with-spool` (`2020-spool`) in a table; these shots render 800 px wide.
- `KITS` in `scene.py` sets the colours of each assembly's shots: black and acid green for 3030, blue for 2020. `exploded` and `print` use the red `Neutral` kit, which matches the model's own colours. `section.png` is a FreeCAD image.
