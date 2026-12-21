"""Export both assemblies as fine meshes for scene.py. Runs in FreeCADCmd; see render.sh."""
import json, os
import FreeCAD, MeshPart
import numpy as np

OUT = os.environ["OUT"]
BEARING_PARTS = ("Part__Feature", "Part__Feature001", "Part__Feature002")

doc = FreeCAD.openDocument(os.environ["MODEL"])
os.makedirs(OUT, exist_ok=True)
exported = set()


def export(obj):
    """Write the mesh in the part's own coordinates, once per part."""
    if obj.Name not in exported:
        shape = obj.Shape.copy()
        shape.Placement = FreeCAD.Placement()
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01, AngularDeflection=0.08)
        points, faces = mesh.Topology
        np.savez(os.path.join(OUT, obj.Name + ".npz"),
                 points=np.array([tuple(p) for p in points], dtype=np.float32),
                 faces=np.array(faces, dtype=np.int32))
        exported.add(obj.Name)
        print("mesh", obj.Name, len(faces))
    return obj.Name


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
with open(os.path.join(OUT, "scene.json"), "w") as f:
    json.dump(scene, f, indent=1)
print("EXPORT OK")
