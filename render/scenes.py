"""The pictures on rinsesoft.com, built and lit in Blender (Cycles) from this one file. See render/README.md.

Aluminium is the client's business. Walnut is what Rinsesoft builds. Everything else stays quiet.

blender -b --factory-startup -P render/scenes.py -- <scene> <width> <height> <samples> <out.png>
"""
import math
import random
import sys

import bpy
from mathutils import Matrix, Vector

name, width, height, samples, out = sys.argv[sys.argv.index("--") + 1:]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---- Materials ----


def material(label, metallic, roughness, colour):
    m = bpy.data.materials.new(label)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Base Color"].default_value = (*colour, 1)
    return m, nodes, links, shader


def mapped_noise(nodes, links, scale, noise_scale, detail=4, coordinates="Object"):
    """Noise stretched along an axis: the start of both a brushed finish and a wood grain."""
    where, stretch, noise = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping"), nodes.new("ShaderNodeTexNoise")
    stretch.inputs["Scale"].default_value = scale
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = detail
    links.new(where.outputs[coordinates], stretch.inputs["Vector"])
    links.new(stretch.outputs["Vector"], noise.inputs["Vector"])
    return stretch, noise


def surface(nodes, links, shader, height_from, strength, distance, edge):
    """Rounded edges that catch the light, plus a fine surface texture."""
    bevel, bump = nodes.new("ShaderNodeBevel"), nodes.new("ShaderNodeBump")
    bevel.samples = 6
    bevel.inputs["Radius"].default_value = edge
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = distance
    links.new(height_from, bump.inputs["Height"])
    if edge:
        links.new(bevel.outputs["Normal"], bump.inputs["Normal"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])


def aluminium(label, colour=(.80, .81, .82), roughness=.3, brush=(1, 1, 1), brush_scale=60, strength=.05, edge=.05):
    m, nodes, links, shader = material(label, 1, roughness, colour)
    _, noise = mapped_noise(nodes, links, brush, brush_scale)
    surface(nodes, links, shader, noise.outputs["Fac"], strength, .02, edge)
    return m


def walnut(label, grain=(.12, 1, 1), size=1.0, edge=.05):
    m, nodes, links, shader = material(label, 0, .36, (.2, .1, .05))
    stretch, figure = mapped_noise(nodes, links, grain, 1.1 * size, 5)
    figure.inputs["Distortion"].default_value = 1.1
    board = nodes.new("ShaderNodeAttribute")  # every piece is cut from its own board
    board.attribute_name = "board"
    links.new(board.outputs["Vector"], stretch.inputs["Location"])
    rings, ramp = nodes.new("ShaderNodeMath"), nodes.new("ShaderNodeValToRGB")
    rings.operation = "PINGPONG"
    rings.inputs[1].default_value = .085
    links.new(figure.outputs["Fac"], rings.inputs[0])
    spread = nodes.new("ShaderNodeMath")
    spread.operation = "MULTIPLY"
    spread.inputs[1].default_value = 11.7
    links.new(rings.outputs[0], spread.inputs[0])
    fine_map, fine = mapped_noise(nodes, links, (grain[0] * .35, grain[1] * 9, grain[2] * 9), 5 * size, 3)
    links.new(board.outputs["Vector"], fine_map.inputs["Location"])
    mix = nodes.new("ShaderNodeMath")
    mix.operation = "MULTIPLY_ADD"
    mix.inputs[1].default_value = .62
    share = nodes.new("ShaderNodeMath")
    share.operation = "MULTIPLY"
    share.inputs[1].default_value = .42
    links.new(fine.outputs["Fac"], share.inputs[0])
    links.new(spread.outputs[0], mix.inputs[0])
    links.new(share.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], ramp.inputs["Fac"])
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = .12, (.030, .015, .009, 1)
    stops[1].position, stops[1].color = .88, (.205, .108, .056, 1)
    middle = stops.new(.5)
    middle.color = (.105, .051, .026, 1)
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Coat Weight"].default_value = .35
    shader.inputs["Coat Roughness"].default_value = .22
    surface(nodes, links, shader, fine.outputs["Fac"], .12, .02, edge)
    return m


def leather():
    m, nodes, links, shader = material("leather", 0, .42, (.016, .015, .015))
    where, cells = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexVoronoi")
    cells.feature = "SMOOTH_F1"
    cells.inputs["Scale"].default_value = 17
    cells.inputs["Smoothness"].default_value = .35
    links.new(where.outputs["Object"], cells.inputs["Vector"])
    surface(nodes, links, shader, cells.outputs["Distance"], .4, .025, 0)
    return m


# ---- Parts. x runs right, z towards the camera, y up; put() turns that into Blender's axes. ----
ALU, DARK = "aluminium", "dark"
meshes = {}
origin = [0.0, 0.0, 0.0]  # x, z and turn of the group being placed


def put(x, y, z):
    ox, oz, a = origin
    return Vector((x * math.cos(a) + z * math.sin(a) + ox, -(-x * math.sin(a) + z * math.cos(a) + oz), y))


def group(x=0.0, z=0.0, degrees=0.0):
    origin[:] = [x, z, math.radians(degrees)]


class within:
    """Place parts relative to a point and turn, then go back."""

    def __init__(self, x, z, degrees):
        self.at = put(x, 0, z)
        self.degrees = degrees

    def __enter__(self):
        self.before = origin[:]
        origin[:] = [self.at.x, -self.at.y, self.before[2] + math.radians(self.degrees)]

    def __exit__(self, *_):
        origin[:] = self.before


def solid(points, faces, mat, smooth=False):
    verts, polys, boards, smooths = meshes.setdefault(mat, ([], [], [], []))
    first = len(verts)
    verts.extend(points)
    board = tuple(random.random() * 40 for _ in range(3))
    for face in faces:
        polys.append([first + i for i in face])
        boards.append(board)
        smooths.append(smooth)


BOX = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def box(x, y, z, w, h, d, mat):
    """x and z: centre. y: underside."""
    points = [put(x + sx * w / 2, y + sy * h, z + sz * d / 2) for sx in (-1, 1) for sy in (0, 1) for sz in (-1, 1)]
    solid(points, BOX, mat)


def prism(outline, y, h, mat):
    """An outline seen from above, (x, z) points in order, given a height."""
    n = len(outline)
    points = [put(x, y + dy, z) for dy in (0, h) for x, z in outline]
    solid(points, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], mat)


def roll(z, y, depth, radius, mat):
    """A padded edge running across the picture, its near side rounded over."""
    outline = [(z + radius * (1 - math.cos(a)), y - radius * (1 - math.sin(a))) for a in (i / 16 * math.pi / 2 for i in range(17))] + [(z + depth, y)]
    outline.insert(0, (z, y - 3))
    points = [put(x, py, pz) for x in (-90, 90) for pz, py in outline]
    n = len(outline)
    solid(points, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], mat, True)


def softbox(at, target, w, h, power, colour=(1, 1, 1)):
    lamp = bpy.data.lights.new("softbox", "AREA")
    lamp.shape, lamp.size, lamp.size_y, lamp.energy, lamp.color = "RECTANGLE", w, h, power, colour
    o = bpy.data.objects.new("softbox", lamp)
    o.location = put(*at)
    o.rotation_euler = (put(*target) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    scene.collection.objects.link(o)


def sky(top, horizon):
    """A studio dome, light above and darker at the horizon: what the metal reflects."""
    world = bpy.data.worlds.new("studio")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    where, split, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*[horizon * c for c in (.95, .98, 1)], 1)
    ramp.color_ramp.elements[1].color = (*[top * c for c in (.96, .985, 1)], 1)
    ramp.color_ramp.elements[1].position = .8
    links.new(where.outputs["Generated"], split.inputs["Vector"])
    links.new(split.outputs["Z"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], next(n for n in nodes if n.type == "BACKGROUND").inputs["Color"])


def camera(at, azimuth, elevation, distance, fov, blur=0, shift=(0, 0), focus=None):
    lens = bpy.data.cameras.new("camera")
    lens.angle, lens.clip_end, lens.shift_x, lens.shift_y = math.radians(fov), 1000, *shift
    o = bpy.data.objects.new("camera", lens)
    a, e = math.radians(azimuth), math.radians(elevation)
    target = put(*at)
    o.location = target + distance * put(math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e))
    o.rotation_euler = (target - o.location).to_track_quat("-Z", "Y").to_euler()
    if blur:
        lens.dof.use_dof, lens.dof.aperture_fstop = True, blur
        lens.dof.focus_distance = (put(*(focus or at)) - o.location).length
    scene.collection.objects.link(o)
    scene.camera = o


def bench():
    """Black leather under three soft lights: how every assembly is shown."""
    roll(-60, 0, 160, .1, "leather")
    sky(.30, .05)
    softbox((-16, 20, 4), (0, 1, 0), 9, 9, 2300, (1, .97, .93))
    softbox((18, 9, 20), (3, 1, 0), 16, 6, 2200, (.95, .97, 1))
    softbox((-8, 16, -22), (0, 2, 0), 26, 6, 1500, (.95, .97, 1))


# One end of the walnut part, (x, z): two dovetail tails that widen toward their ends at a 1:6 slope, so the
# joint can't pull apart. The grain runs along the part, through the tails. The aluminium keeps a ledge under each
# tail, so the walnut can't drop through; screws up through the ledge, out of sight, stop it lifting out.
TAILS = [(2.4, -3), (2.4, -2.2), (4.5, -2.55), (4.5, -.35), (2.4, -.7), (2.4, .7), (4.5, .35), (4.5, 2.55), (2.4, 2.2), (2.4, 3)]
LEDGE = .8


def part(left, right, y, h, mat):
    """One solid between two ends, each a list of (x, z) from far to near: plain, or cut with TAILS down to the ledge."""
    points, faces = [], []

    def face(*corners):
        faces.append(tuple(range(len(points), len(points) + len(corners))))
        points.extend(put(x, y + up, z) for x, up, z in corners)

    def wall(a, b, low, high):
        face((a[0], low, a[1]), (a[0], high, a[1]), (b[0], high, b[1]), (b[0], low, b[1]))

    for end in (left, right[::-1]):
        for a, b in zip(end, end[1:]):
            wall(a, b, LEDGE, h)
        wall(end[0], end[-1], 0, LEDGE)
        for tail in (end[1:5], end[5:9]):
            if tail and len(end) > 2:
                face(*[(x, LEDGE, z) for x, z in tail])
    wall(left[-1], right[-1], 0, h)
    wall(right[0], left[0], 0, h)
    face(*[(x, h, z) for x, z in right + left[::-1]])
    face(*[(x, 0, z) for x, z in (left[0], left[-1], right[-1], right[0])])
    solid(points, faces, mat)


def bar(left, right, sockets="", mat="brushed", h=2.4):
    """An aluminium part from left to right. "l" and "r" in sockets: that end is cut to take a walnut tail."""
    near = [(left + x + .02, z) for x, z in TAILS] if "l" in sockets else [(left, -3), (left, 3)]
    far = [(right - x - .02, z) for x, z in TAILS] if "r" in sockets else [(right, -3), (right, 3)]
    part(near, far, 0, h, mat)


def key(x=0, lift=0, mat="walnut-slab", h=2.42):
    """The walnut part, a tail at each end. Seated at x, or held above it."""
    part([(x - t + .02, z) for t, z in TAILS], [(x + t - .02, z) for t, z in TAILS], lift, h, mat)


def assembly(stage):
    """Aluminium parts and the walnut made to fit between them. 0: apart. 1: one fitted. 2: all joined. 3: extended."""
    seats = (-32, -16, 0, 16, 32) if stage == 3 else (-8, 8)
    end = seats[-1] + (40 if stage == 3 else 11)
    edges = [-end, *seats, end]
    for left, right in zip(edges, edges[1:]):
        bar(left, right, ("" if left == -end else "l") + ("" if right == end else "r"))
    for seat in seats if stage >= 2 else seats[:stage]:
        key(seat)


def knurl(radius, length, across, along, sides):
    """A bar cut with fine diamonds, lying along x. Every diamond is a real four-sided point, so it catches light as one."""
    nx, na = int(length / along * 4), int(sides * 4)
    points, faces = [], []
    for i in range(nx + 1):
        for j in range(na + 1):
            peak = min(abs((i + j) % 4 - 2), abs((i - j) % 4 - 2)) / 2
            r, t = radius - across * .36 * (1 - peak), (j / na - .5) * sides * across / radius
            points.append(put(-length / 2 + i * along / 4, r * math.cos(t) - radius, r * math.sin(t)))
    for i in range(nx):
        for j in range(na):
            a, b, c, d = (k := i * (na + 1) + j), k + 1, k + na + 2, k + na + 1
            faces += [(a, b, c), (a, c, d)] if (i - j) % 4 == 2 else [(a, b, d), (b, c, d)]
    solid(points, faces, "machined")


def stacks():
    """Five stacks of work, one of them wrong."""
    for i in (0, 1, 2, 4):
        with within(-10 + i * 5, 0, (i * 37 % 9) - 4):
            for j in range(4):
                box(0, j * 1.9, 0, 1.88, 1.88, 1.88, ALU)
    for x, z, a in ((4.6, -.6, 14), (6.2, 2.2, 52), (3.6, 3.6, -28), (6.4, 5, 9)):
        with within(x, z, a):
            box(0, 0, 0, 1.88, 1.88, 1.88, ALU)


def guide(idea):
    if idea == "gap":  # the part that is missing
        bar(-60, 0, "r")
        bar(0, 60, "l")
        camera((0, 1, 0), 30, 38, 40, 36)
    elif idea == "beam":  # an outside part, joined to yours
        notch = [(z, 2.4 - x) for x, z in TAILS]
        prism([(-60, 0), (-60, -7), (60, -7), (60, 0), *reversed(notch)], LEDGE, 2.4 - LEDGE, "brushed")
        prism([(-60, 0), (-60, -7), (60, -7), (60, 0)], 0, LEDGE, "brushed")
        with within(0, 2.4, 90):
            part([(-60, -3), (-60, 3)], [(x - .02, z) for x, z in TAILS], 0, 2.42, "walnut-beam")
        camera((0, 1, 1), 34, 40, 46, 36)
    elif idea == "steps":  # one seated, the next ones in order
        bar(-70, -13, "r")
        bar(-13, 0, "lr")
        bar(0, 13, "lr")
        bar(13, 70, "l")
        for x, lift in ((-13, 0), (0, 3.6), (13, 7.2)):
            key(x, lift)
        camera((0, 3, 0), 26, 32, 66, 36)
    elif idea == "hub":  # everything meets at one part
        half = [(x + 1.2, z) for x, z in TAILS]
        prism(half + [(-z, x) for x, z in half] + [(-x, -z) for x, z in half] + [(z, -x) for x, z in half], 0, 2.5, DARK)
        for turn in (0, 90, 180, 270):
            with within(0, 0, turn):
                bar(1.22, 60, "l")
        camera((0, 1, 0), 32, 46, 52, 36)
    elif idea == "copies":  # one original, and the parts made from it
        for i in range(5):
            with within(0, (i - 2) * -7.6, 0):
                key(mat="brushed" if i == 0 else "walnut-slab")
        camera((0, 1, .6), 50, 38, 66, 36)
    elif idea == "names":  # one shape, three finishes
        for i, mat in enumerate(("walnut-slab", "brushed", DARK)):
            with within(0, (i - 1) * -8.4, 0):
                key(mat=mat)
        camera((0, 1, .4), 50, 38, 52, 36)
    elif idea == "crooked":  # the parts are out of line, so the walnut waits
        bar(-60, -1, "r")
        with within(1.5, 2.2, -11):
            bar(0, 60, "l")
        key(0, 5.5)
        camera((1, 2.6, 0), 28, 36, 52, 36)
    elif idea == "seam":  # two materials, one part
        bar(-60, 0, "r")
        bar(0, 60, "l")
        key()
        camera((3, 2.4, .6), 38, 44, 21, 36)
    elif idea == "fifth":
        stacks()
        camera((0, 3, 1), 14, 24, 58, 30)
    else:
        raise SystemExit(f"unknown guide: {idea}")


def place_scene():
    if name.startswith("stage"):
        assembly(int(name[-1]))
        bench()
        camera((1.2, .8, 0), 30, 36, 66, 36, blur=2.2, focus=(0, 2, 3))
    elif name == "knurl":  # machined metal, lit low from one side
        knurl(22, 70, .26, .47, 138)
        sky(.04, .01)
        softbox((20, 14, -16), (8, 0, -2), 16, 3, 2600, (1, .97, .93))
        softbox((26, 9, 10), (12, 0, 2), 4, 9, 600, (.95, .97, 1))
        camera((0, 0, 0), 16, 58, 28, 40, blur=2.4, focus=(8, 0, 0))
    elif name in ("hero", "hero-tall", "joint"):  # a walnut part made to fit: what we build, seated in what is there
        bar(-60, 0, "r", h=3)
        bar(0, 60, "l", h=3)
        key(lift=3.4 if name == "joint" else 0, h=3.02)
        roll(-60, 0, 160, .1, "leather")
        sky(.22, .04)
        softbox((-9, 13, 3), (0, 1, 0), 7, 7, 1100, (1, .97, .93))
        softbox((9, 5, 13), (1, 1, 0), 9, 4, 700, (.95, .97, 1))
        softbox((-8, 10, -12), (0, 2, 0), 12, 5, 330, (.95, .97, 1))
        if name == "hero":
            camera((0, 1.5, .4), 30, 36, 37, 40, blur=2.2, shift=(-.235, .01), focus=(0, 3, 2.6))
        elif name == "hero-tall":
            camera((0, 1.5, .4), 30, 38, 30, 34, blur=2.2, focus=(0, 3, 2.6))
        else:
            camera((-.2, 3, .4), 30, 32, 40, 40, blur=2.2, focus=(0, 4, 2.6))
    elif name.startswith("guide-"):  # one idea per guide
        guide(name.removeprefix("guide-"))
        bench()
    elif name.startswith("blend-"):  # metal for rules, walnut for AI, and the two as one part
        kind = name.removeprefix("blend-")
        seam = {"rules": 5, "ai": -5, "both": 0}[kind]
        if kind != "ai":
            bar(seam - 11, seam + 2.4, "r")
        if kind != "rules":
            part([(seam + 2.4 - t + .02, z) for t, z in TAILS], [(seam + 11, -3), (seam + 11, 3)], 0, 2.42, "walnut-slab")
        bench()
        camera((0, .9, 0), 30, 36, 44, 34)
    elif name == "leather":  # a hide, lit low from one side
        roll(-60, 0, 160, .1, "leather")
        sky(.10, .02)
        softbox((14, 5, -10), (3, 0, 0), 10, 3, 1100, (1, .97, .93))
        softbox((3, 5, -13), (3, 0, 0), 9, 2, 330, (.95, .97, 1))
        camera((-3, 0, 0), 12, 42, 24, 40, blur=2, focus=(4, 0, 3))
    else:
        raise SystemExit(f"unknown scene: {name}")


place_scene()
library = {
    ALU: lambda: aluminium("aluminium", roughness=.34),
    DARK: lambda: aluminium("dark", (.12, .125, .13), .42),
    "walnut-slab": lambda: walnut("walnut-slab", (.10, 1, 1), .75, .08),
    "walnut-beam": lambda: walnut("walnut-beam", (1, .06, 1), .5, .08),
    "brushed": lambda: aluminium("brushed", (.56, .57, .58), .30, (.012, 1, 1), 70, .28, .03),
    "leather": leather,
    "machined": lambda: aluminium("machined", (.62, .62, .63), .24, (1, 1, 1), 60, .01, .004),
}
for key, (verts, polys, boards, smooths) in meshes.items():
    mesh = bpy.data.meshes.new(key)
    mesh.from_pydata(verts, [], polys)
    mesh.polygons.foreach_set("use_smooth", smooths)
    mesh.attributes.new("board", "FLOAT_VECTOR", "FACE").data.foreach_set("vector", [c for b in boards for c in b])
    mesh.materials.append(library[key]())
    mesh.validate()
    scene.collection.objects.link(bpy.data.objects.new(key, mesh))

scene.render.engine = "CYCLES"
gpu = bpy.context.preferences.addons["cycles"].preferences
gpu.compute_device_type = "METAL"
gpu.get_devices()
for device in gpu.devices:
    device.use = device.type == "METAL"
scene.cycles.device = "GPU"
scene.cycles.samples = int(samples)
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 8
scene.render.resolution_x, scene.render.resolution_y = int(width), int(height)
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
