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

# layout and set name functions below; view points from the scene to the camera
WALL_VIEW = (-1, -0.9, 0.55)
SHOTS = {
    "3030": dict(width=800, layout="assembled", args=("Assembly3030", False), set="wall", view=WALL_VIEW, aspect=0.625),
    "3030-spool": dict(width=800, layout="assembled", args=("Assembly3030", True), set="wall", view=WALL_VIEW, aspect=0.8),
    "2020": dict(width=800, layout="assembled", args=("Assembly2020", False), set="wall", view=WALL_VIEW, aspect=0.625),
    "2020-spool": dict(width=800, layout="assembled", args=("Assembly2020", True), set="wall", view=WALL_VIEW, aspect=0.8),
    "exploded": dict(layout="exploded", args=("Assembly3030",), kit="Neutral", set="plain", view=(-0.5, -1, 0.3), aspect=0.28),
    "print": dict(layout="print_bed", args=(), kit="Neutral", set="bed", view=(-0.05, -1, 0.75), aspect=0.36),
}
# Order along the axle in the exploded view, by link name; the gap in mm follows each part
EXPLODED = (("RodLink", 18), ("NutFree", 12), ("WasherFree", 12), ("BearingFree", 18), ("HalfFree", 20),
            ("HalfMount", 18), ("BearingMount", 12), ("WasherMount", 24), ("MountRight", 40), ("NutTrap", 0))
MOUNT_SCREWS, SCREW_PULL = ("ScrewM6Left", "ScrewM6Right"), 30
# Parts on the print bed: label, X, Y in mm, turn in degrees
PRINT_BED = (("SpoolHalf", 0, 0, 0), ("Mount3030", 81, 0, 14), ("Mount2020", 175, 0, 14))
# Print direction in the part's own coordinates
PRINTED = {"SpoolHalf": (0, 0, 1), "Mount3030": (0, 1, 0), "Mount2020": (0, 1, 0)}

p = argparse.ArgumentParser()
p.add_argument("--shot", choices=SHOTS, required=True)
p.add_argument("--width", type=int, help="image width in px; default: the shot's width, or 1600")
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


def srgb(hex_colour):
    """Linear RGB from an sRGB hex colour."""
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def petg(label, direction, matrix, colour):
    """PETG. The layer lines tilt the normal analytically: they are close to one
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
    color = n.scale(colour, n.math("SUBTRACT", 1, groove))
    n.bsdf_set(Base_Color=color, Normal=normal, IOR=1.57,
               Roughness=n.remap(n.noise(coord, 0.15), 0.16, 0.28),
               Subsurface_Weight=0.06, Subsurface_Scale=0.01,
               Subsurface_Radius=tuple(0.1 + 0.9 * c / max(colour) for c in colour))
    return n.mat


def metal(name, color, roughness, bevel, spread=0.05):
    n = Nodes(name)
    coord = n.add("TexCoord").outputs["Object"]
    n.bsdf_set(Base_Color=(*color, 1), Metallic=1.0, Normal=n.bevel(bevel),
               Roughness=n.remap(n.noise(coord, 0.8), roughness - spread, roughness + spread))
    return n.mat


def aluminium(name, colour, roughness, coat=0.0):
    """Anodised aluminium with faint die lines along the extrusion (world Y)."""
    n = Nodes(name)
    pos = n.add("NewGeometry").outputs["Position"]
    lines = n.noise(n.vec("MULTIPLY", pos, (1, 0.004, 1)), 90, 4)
    normal = n.bevel(0.25)
    # A clear coat gives dark anodising highlights on its edges and slot walls
    n.bsdf_set(Base_Color=(*colour, 1), Metallic=1.0, Normal=normal,
               Roughness=n.remap(lines, roughness - 0.11, roughness + 0.11),
               Coat_Weight=coat, Coat_Roughness=0.3, Coat_Normal=normal)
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


def pei():
    """Dark powder-coated PEI print bed."""
    n = Nodes("PEI")
    pos = n.add("NewGeometry").outputs["Position"]
    grain = n.noise(pos, 480, 1)
    bump = n.add("Bump")
    bump.inputs["Strength"].default_value = 0.4
    bump.inputs["Distance"].default_value = 0.002
    n.set(bump.inputs["Height"], grain)
    n.bsdf_set(Base_Color=(0.022, 0.022, 0.024, 1), Roughness=n.remap(n.noise(pos, 1.5), 0.42, 0.52),
               Normal=bump.outputs[0])
    return n.mat


BLACK = black_plastic()
NICKEL = metal("Nickel", (0.70, 0.66, 0.59), 0.2, 0.15)
# Colour schemes: RatRig black and acid green for 3030, LDO Voron blue for 2020; a shot's kit overrides its assembly's
KITS = {
    "Neutral": dict(plastic=(0.62, 0.006, 0.008), extrusion=aluminium("Aluminium", (0.72, 0.73, 0.75), 0.35)),
    "Assembly3030": dict(plastic=srgb("A2E02A"), extrusion=aluminium("Black anodised", srgb("4A4F53"), 0.32, coat=0.6)),
    "Assembly2020": dict(plastic=srgb("3D74A3"), extrusion=aluminium("Blue anodised", srgb("1A6FC4"), 0.28)),
}


def material(label, matrix, kit):
    if label in PRINTED:
        return petg(label, PRINTED[label], matrix, KITS[kit]["plastic"])
    if label.startswith("Extrusion"):
        return KITS[kit]["extrusion"]
    if label.startswith(("Screw", "Nut", "Lock nut", "Rod")) or label in ("Washer", "bearing"):
        return NICKEL
    if label == "Spool":
        return BLACK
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


with open(os.path.join(MESHES, "scene.json")) as f:
    ASSEMBLIES = json.load(f)


def bounds(mesh, matrix):
    points = np.load(os.path.join(MESHES, mesh + ".npz"))["points"] @ np.array(matrix.to_3x3()).T
    points += np.array(matrix.translation)
    return points.min(0), points.max(0)


# Layouts return (name, label, mesh, matrix in mm, colour scheme) for every object

def assembled(assembly, with_spool):
    return [(p["name"], p["label"], p["mesh"], Matrix(p["matrix"]), assembly) for p in ASSEMBLIES[assembly]
            if with_spool or p["label"] != "Spool"]


def exploded(assembly):
    links = {}
    for name, label, mesh, matrix, kit in assembled(assembly, False):
        if label == "SpoolHalf":
            mesh += "-punched"
        links.setdefault(name, []).append((name, label, mesh, matrix, kit))
    result, x, shift = [], 0, {}
    for name, gap in EXPLODED:
        boxes = [bounds(mesh, matrix) for _, _, mesh, matrix, _ in links[name]]
        left, right = min(lo[0] for lo, _ in boxes), max(hi[0] for _, hi in boxes)
        shift[name] = x - left
        x += right - left + gap
    for name in MOUNT_SCREWS:
        shift[name] = shift["MountRight"] - SCREW_PULL
    for name, dx in shift.items():
        result += [(n, l, m, Matrix.Translation((dx - x / 2, 0, 0)) @ mat, k) for n, l, m, mat, k in links[name]]
    return result


def print_bed():
    meshes = {p["label"]: p["mesh"] for parts in ASSEMBLIES.values() for p in parts}
    result = []
    for label, x, y, turn in PRINT_BED:
        upright = Vector(PRINTED[label]).rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4()
        matrix = Matrix.Rotation(math.radians(turn), 4, "Z") @ upright
        lo, hi = bounds(meshes[label], matrix)
        middle = (PRINT_BED[0][1] + PRINT_BED[-1][1]) / 2
        matrix = Matrix.Translation((x - (lo[0] + hi[0]) / 2 - middle, y - (lo[1] + hi[1]) / 2, -lo[2])) @ matrix
        result.append((label, label, meshes[label], matrix, None))
    return result


shot = SHOTS[args.shot]
corners = []
for name, label, mesh_name, matrix, kit in globals()[shot["layout"]](*shot["args"]):
    mesh = load(mesh_name)
    mesh.materials.append(material(label, matrix, shot.get("kit", kit)))
    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = Matrix.Scale(S, 4) @ matrix
    scene.collection.objects.link(obj)
    corners += [obj.matrix_world @ v.co for v in mesh.vertices]


# --- sets: backdrop and lights -----------------------------------------------

def plane(location, rotation, mat):
    bpy.ops.mesh.primitive_plane_add(size=60, location=location, rotation=rotation)
    bpy.context.object.data.materials.append(mat)


def softbox(name, location, target, size, watts, color=(1, 1, 1), hidden=False):
    light = bpy.data.lights.new(name, "AREA")
    light.shape, light.size, light.size_y = "RECTANGLE", *size
    light.energy, light.color = watts, color
    obj = bpy.data.objects.new(name, light)
    obj.location = location
    obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    obj.visible_camera = not hidden
    scene.collection.objects.link(obj)


def ambient(strength, below=None, backdrop=None):
    """Light from all sides, fading to the strength `below` at the bottom so that metal gets contrast.
    backdrop is the colour the camera sees instead."""
    world = scene.world = bpy.data.worlds.new("World")
    world.use_nodes = True
    tree = world.node_tree
    light = next(n for n in tree.nodes if n.type == "BACKGROUND")
    light.inputs[0].default_value = (0.8, 0.85, 0.9, 1)
    light.inputs[1].default_value = strength
    if below is not None:
        coord, split = tree.nodes.new("ShaderNodeTexCoord"), tree.nodes.new("ShaderNodeSeparateXYZ")
        fade = tree.nodes.new("ShaderNodeMapRange")
        for i, v in enumerate((-0.35, 0.45, below, strength), 1):
            fade.inputs[i].default_value = v
        tree.links.new(coord.outputs["Generated"], split.inputs[0])
        tree.links.new(split.outputs["Z"], fade.inputs[0])
        tree.links.new(fade.outputs[0], light.inputs[1])
    if backdrop:
        seen, mix = tree.nodes.new("ShaderNodeBackground"), tree.nodes.new("ShaderNodeMixShader")
        seen.inputs[0].default_value = (*backdrop, 1)
        output = next(n for n in tree.nodes if n.type == "OUTPUT_WORLD")
        tree.links.new(tree.nodes.new("ShaderNodeLightPath").outputs["Is Camera Ray"], mix.inputs[0])
        tree.links.new(light.outputs[0], mix.inputs[1])
        tree.links.new(seen.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], output.inputs[0])


def set_wall():
    # The extrusion's back face sits on the wall
    plane((max(v.x for v in corners), 0, 0), (0, -math.pi / 2, 0), wall())
    softbox("Key", (-4.0, 2.2, 5.0), (0.3, 0, 0), (2.5, 2.5), 480, (1, 0.97, 0.93))
    softbox("Side", (-2.0, -5.5, 1.5), (0.3, 0, 0), (1.2, 4), 140, (0.93, 0.96, 1))
    softbox("Front", (-7.0, 0.5, 0.0), (0.3, 0, 0), (4, 3), 60)
    # Faces towards -X mirror this side into the camera, which lifts the spool and cone ends
    softbox("Sheen", (-3.6, 3.6, -2.2), (0, 0, 0), (1.6, 3.0), 20)
    # Surfaces along the axle mirror the space just in front of the wall
    softbox("Rim", (0.7, -0.6, 1.1), (0, -0.15, 0), (1.6, 0.2), 5, hidden=True)
    ambient(0.25)


def set_plain():
    softbox("Top", (0.5, -1.0, 5.0), (0, 0, 0), (7, 1.5), 260, (1, 0.97, 0.93), hidden=True)
    softbox("Front", (-3.0, -6.0, 1.0), (0, 0, 0), (5, 1.5), 130, hidden=True)
    softbox("End", (-6.0, 1.5, 1.5), (0, 0, 0), (2, 3), 80, (0.93, 0.96, 1), hidden=True)
    ambient(0.9, below=0.08, backdrop=(0.9, 0.905, 0.91))


def set_bed():
    plane((0, 0, 0), (0, 0, 0), pei())
    softbox("Key", (-3.0, 1.5, 4.5), (0, 0, 0), (2.5, 2.5), 300, (1, 0.97, 0.93))
    softbox("Front", (2.5, -5.0, 3.0), (0, 0, 0), (3, 2), 170, (0.93, 0.96, 1))
    softbox("Back", (0.5, 5.0, 2.0), (0, 0, 0), (6, 1.5), 90)
    ambient(0.3)


globals()["set_" + shot["set"]]()


# --- camera ------------------------------------------------------------------

camera = bpy.data.cameras.new("Camera")
camera.lens = 85
cam = bpy.data.objects.new("Camera", camera)
VIEW = Vector(shot["view"])
cam.rotation_euler = (-VIEW).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(cam)
scene.camera = cam

r = scene.render
r.resolution_x = args.width or shot.get("width", 1600)
r.resolution_y = round(r.resolution_x * shot["aspect"])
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
