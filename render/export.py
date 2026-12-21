"""Export both assemblies as fine meshes for scene.py. Runs in FreeCADCmd; see render.sh."""
import json, os
import FreeCAD, MeshPart, Part
import numpy as np

OUT = os.environ["OUT"]
BEARING_PARTS = ("Part__Feature", "Part__Feature001", "Part__Feature002")

doc = FreeCAD.openDocument(os.environ["MODEL"])
os.makedirs(OUT, exist_ok=True)
exported = set()


def punched(shape):
    """The cone without its sacrificial layer: the axle hole, its narrowest bore, cut right through."""
    radius = min(f.Surface.Radius for f in shape.Faces if isinstance(f.Surface, Part.Cylinder))
    return shape.cut(Part.makeCylinder(radius, 200, FreeCAD.Vector(-100, 0, 0), FreeCAD.Vector(1, 0, 0)))


def export(obj, suffix="", change=lambda shape: shape):
    """Write the mesh in the part's own coordinates, once per part."""
    if obj.Name + suffix not in exported:
        shape = obj.Shape.copy()
        shape.Placement = FreeCAD.Placement()
        shape = change(shape)
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.08)
        points, faces = mesh.Topology
        np.savez(os.path.join(OUT, obj.Name + suffix + ".npz"),
                 points=np.array([tuple(p) for p in points], dtype=np.float32),
                 faces=np.array(faces, dtype=np.int32))
        exported.add(obj.Name + suffix)
        print("mesh", obj.Name + suffix, len(faces))
    return obj.Name + suffix


scene = {}
for assembly in (doc.Assembly, doc.Assembly001):
    parts = scene[assembly.Label] = []
    for link in assembly.Group:
        if link.TypeId != "App::Link":
            continue
        target = link.LinkedObject
        if target.TypeId == "App::Part":
            items = [(doc.getObject(n), "bearing", link.Placement * doc.getObject(n).Placement)
                     for n in BEARING_PARTS]
        else:
            items = [(target, target.Label, link.Placement)]
        for obj, label, placement in items:
            m = placement.Matrix.A
            parts.append({"name": link.Name, "label": label, "mesh": export(obj),
                          "matrix": [m[i:i + 4] for i in range(0, 16, 4)]})
export(doc.Body001, "-punched", punched)
with open(os.path.join(OUT, "scene.json"), "w") as f:
    json.dump(scene, f, indent=1)
print("EXPORT OK")
