"""Build the studio scene from the exported meshes and render it. Runs in Blender; see render.sh.

Arguments after `--`: --shot NAME --width PX --samples N --out DIR [--blend FILE]
    [--crop X0 Y0 X1 Y1]
"""
import argparse, json, math, os, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
MESHES = os.path.join(HERE, "meshes")
S = 0.01  # Blender units per mm; object coordinates stay in mm
VIEW = Vector((-1, -0.9, 0.55))

SHOTS = {
    "3030": ("Assembly3030", False),
    "3030-spool": ("Assembly3030", True),
    "2020": ("Assembly2020", False),
    "2020-spool": ("Assembly2020", True),
}
# Print direction in the part's own coordinates
PRINTED = {"CenteringCone": (-1, 0, 0), "Spacer": (1, 0, 0),
           "Mount3030": (0, 1, 0), "Mount2020": (0, 1, 0)}

p = argparse.ArgumentParser()
p.add_argument("--shot", choices=SHOTS, required=True)
p.add_argument("--width", type=int, default=1600)
p.add_argument("--samples", type=int, default=256)
p.add_argument("--out", default=os.path.join(HERE, "out"))
p.add_argument("--blend", help="also save the scene to this .blend file")
p.add_argument("--crop", type=float, nargs=4, help="render only this region, as 0-1 fractions from bottom left")
args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


# --- materials ---------------------------------------------------------------

class Nodes:
    """Small helper for building shader node trees."""

    def __init__(self, name):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.tree = self.mat.node_tree
        self.bsdf = next(n for n in self.tree.nodes if n.type == "BSDF_PRINCIPLED")

    def add(self, kind, *inputs, **props):
        node = self.tree.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(node, k, v)
        for i, v in enumerate(inputs):
            self.set(node.inputs[i], v)
        return node

    def set(self, socket, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.tree.links.new(v, socket)
        elif v is not None:
            socket.default_value = v

    def math(self, op, *a):
        return self.add("Math", *a, operation=op).outputs[0]

    def vec(self, op, *a):
        node = self.add("VectorMath", *a, operation=op)
        return node.outputs["Value" if op == "DOT_PRODUCT" else "Vector"]

    def scale(self, v, k):
        node = self.add("VectorMath", v, operation="SCALE")
        self.set(node.inputs["Scale"], k)
        return node.outputs["Vector"]

    def bevel(self, mm):
        node = self.add("Bevel", samples=8)
        node.inputs["Radius"].default_value = mm * S
        return node.outputs[0]

    def noise(self, vector, scale, detail=3):
        node = self.add("TexNoise")
        self.set(node.inputs["Vector"], vector)
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        return node.outputs[0]

    def remap(self, v, lo, hi):
        return self.math("MULTIPLY_ADD", v, hi - lo, lo)

    def bsdf_set(self, **kw):
        for k, v in kw.items():
            self.set(self.bsdf.inputs[k.replace("_", " ")], v)


def petg(label, direction, matrix):
    """Red PETG. The layer lines tilt the normal analytically: they are close to one
    pixel wide, where the Bump node's screen-space derivatives fail."""
    n = Nodes("PETG " + label)
    d_local = Vector(direction)
    d_world = tuple((matrix.to_3x3() @ d_local).normalized())
    coord = n.add("TexCoord").outputs["Object"]
    layer = n.math("DIVIDE", n.vec("DOT_PRODUCT", coord, tuple(d_local)), 0.2)
    # Each layer bulges as a parabola, so its slope is a sawtooth
    slope = n.remap(n.math("FRACT", layer), 1, -1)
    rand = n.add("TexWhiteNoise", noise_dimensions="1D")
    n.set(rand.inputs["W"], n.math("FLOOR", layer))
    wobble = n.remap(rand.outputs["Value"], -0.05, 0.05)
    tilt = n.math("ADD", n.math("MULTIPLY", slope, 0.42), wobble)
    normal = n.bevel(0.35)
    along = n.vec("DOT_PRODUCT", normal, d_world)
    tangent = n.vec("SUBTRACT", d_world, n.scale(normal, along))
    normal = n.vec("NORMALIZE", n.vec("ADD", normal, n.scale(tangent, tilt)))
    # Dark grooves between layers; the colour also keeps the denoiser from smearing them
    side = n.math("SUBTRACT", 1, n.math("ABSOLUTE", along))
    groove = n.math("MULTIPLY", n.math("POWER", n.math("ABSOLUTE", slope), 4), n.math("MINIMUM", side, 0.5))
    color = n.scale((0.62, 0.006, 0.008), n.math("SUBTRACT", 1, groove))
    n.bsdf_set(Base_Color=color, Normal=normal, IOR=1.57,
               Roughness=n.remap(n.noise(coord, 0.15), 0.16, 0.28),
               Subsurface_Weight=0.06, Subsurface_Scale=0.01,
               Subsurface_Radius=(1.0, 0.1, 0.1))
    return n.mat


def metal(name, color, roughness, bevel, spread=0.05):
    n = Nodes(name)
    coord = n.add("TexCoord").outputs["Object"]
    n.bsdf_set(Base_Color=(*color, 1), Metallic=1.0, Normal=n.bevel(bevel),
               Roughness=n.remap(n.noise(coord, 0.8), roughness - spread, roughness + spread))
    return n.mat


def aluminium():
    """Anodised aluminium with faint die lines along the extrusion (world Y)."""
    n = Nodes("Aluminium")
    pos = n.add("NewGeometry").outputs["Position"]
    lines = n.noise(n.vec("MULTIPLY", pos, (1, 0.004, 1)), 90, 4)
    n.bsdf_set(Base_Color=(0.72, 0.73, 0.75, 1), Metallic=1.0, Normal=n.bevel(0.25),
               Roughness=n.remap(lines, 0.24, 0.46))
    return n.mat


def black_plastic():
    n = Nodes("Black plastic")
    coord = n.add("TexCoord").outputs["Object"]
    n.bsdf_set(Base_Color=(0.012, 0.012, 0.013, 1), Normal=n.bevel(0.4),
               Roughness=n.remap(n.noise(coord, 0.06), 0.3, 0.42), IOR=1.5)
    return n.mat


def wall():
    n = Nodes("Wall")
    pos = n.add("NewGeometry").outputs["Position"]
    bump = n.add("Bump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.01
    n.set(bump.inputs["Height"], n.noise(pos, 14, 5))
    n.bsdf_set(Base_Color=(0.72, 0.73, 0.74, 1), Roughness=0.75, Normal=bump.outputs[0])
    return n.mat


ALUMINIUM, BLACK, WALL = aluminium(), black_plastic(), wall()
NICKEL = metal("Nickel", (0.70, 0.66, 0.59), 0.2, 0.15)
STEEL = metal("Steel", (0.62, 0.63, 0.65), 0.12, 0.1)


def material(label, matrix):
    if label in PRINTED:
        return petg(label, PRINTED[label], matrix)
    if label.startswith("Extrusion"):
        return ALUMINIUM
    if label.startswith("Screw"):
        return NICKEL
    if label == "Spool":
        return BLACK
    if label in ("Washer", "bearing"):
        return STEEL
    raise ValueError("no material for part " + label)


# --- geometry ----------------------------------------------------------------

def load(name):
    if name in bpy.data.meshes:
        return bpy.data.meshes[name].copy()
    data = np.load(os.path.join(MESHES, name + ".npz"))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(data["points"].tolist(), [], data["faces"].tolist())
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(25))
    return mesh


assembly, with_spool = SHOTS[args.shot]
with open(os.path.join(MESHES, "scene.json")) as f:
    parts = json.load(f)[assembly]
corners, back = [], -1e9
for part in parts:
    if part["label"] == "Spool" and not with_spool:
        continue
    matrix = Matrix(part["matrix"])
    mesh = load(part["mesh"])
    mesh.materials.append(material(part["label"], matrix))
    obj = bpy.data.objects.new(part["name"], mesh)
    obj.matrix_world = Matrix.Scale(S, 4) @ matrix
    scene.collection.objects.link(obj)
    points = [obj.matrix_world @ v.co for v in mesh.vertices]
    back = max(back, max(v.x for v in points))
    corners += points

# The extrusion's back face sits on the wall
bpy.ops.mesh.primitive_plane_add(size=60, location=(back, 0, 0), rotation=(0, -math.pi / 2, 0))
bpy.context.object.data.materials.append(WALL)


# --- lights and camera -------------------------------------------------------

def softbox(name, location, target, size, watts, color=(1, 1, 1), hidden=False):
    light = bpy.data.lights.new(name, "AREA")
    light.shape, light.size, light.size_y = "RECTANGLE", *size
    light.energy, light.color = watts, color
    obj = bpy.data.objects.new(name, light)
    obj.location = location
    obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    obj.visible_camera = not hidden
    scene.collection.objects.link(obj)


softbox("Key", (-4.0, 2.2, 5.0), (0.3, 0, 0), (2.5, 2.5), 480, (1, 0.97, 0.93))
softbox("Side", (-2.0, -5.5, 1.5), (0.3, 0, 0), (1.2, 4), 140, (0.93, 0.96, 1))
softbox("Front", (-7.0, 0.5, 0.0), (0.3, 0, 0), (4, 3), 60)
# Faces towards -X mirror this side into the camera, which lifts the spool and cone ends
softbox("Sheen", (-3.6, 3.6, -2.2), (0, 0, 0), (1.6, 3.0), 20)
# Surfaces along the axle mirror the space just in front of the wall
softbox("Rim", (0.7, -0.6, 1.1), (0, -0.15, 0), (1.6, 0.2), 5, hidden=True)

world = scene.world = bpy.data.worlds.new("World")
world.use_nodes = True
background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
background.inputs[0].default_value = (0.8, 0.85, 0.9, 1)
background.inputs[1].default_value = 0.25

camera = bpy.data.cameras.new("Camera")
camera.lens = 85
cam = bpy.data.objects.new("Camera", camera)
cam.rotation_euler = (-VIEW).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(cam)
scene.camera = cam

r = scene.render
r.resolution_x = args.width
r.resolution_y = round(args.width * (0.8 if with_spool else 0.625))
bpy.context.view_layer.update()
cam.location, _ = cam.camera_fit_coords(
    bpy.context.evaluated_depsgraph_get(), [c for v in corners for c in v])
cam.location += VIEW.normalized() * cam.location.length * 0.08


# --- render ------------------------------------------------------------------

r.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = args.samples
scene.cycles.sample_clamp_indirect = 3
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.view_settings.view_transform = "Khronos PBR Neutral"
r.image_settings.file_format = "PNG"
r.filepath = os.path.join(args.out, args.shot + ".png")
if args.crop:
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = args.crop
if args.blend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.blend))
bpy.ops.render.render(write_still=True)
print("RENDER OK", r.filepath)
