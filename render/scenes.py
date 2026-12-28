"""The pictures on rinsesoft.com, built and lit in Blender (Cycles) from this one file. See render/README.md.

Brushed metal, walnut and leather recur in one light; none of them stands for anything by itself.

blender -b --factory-startup -P render/scenes.py -- <scene> <width> <height> <samples> <out.png>
"""
import math
import random
import sys

import bpy
from mathutils import Vector, noise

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


def leather(label="leather", colour=(.016, .015, .015)):
    m, nodes, links, shader = material(label, 0, .42, colour)
    where, cells = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeTexVoronoi")
    cells.feature = "SMOOTH_F1"
    cells.inputs["Scale"].default_value = 17
    cells.inputs["Smoothness"].default_value = .35
    links.new(where.outputs["Object"], cells.inputs["Vector"])
    surface(nodes, links, shader, cells.outputs["Distance"], .4, .025, 0)
    return m


# ---- Parts. x runs right, z towards the camera, y up; put() turns that into Blender's axes. ----
ALU, DARK, WOOD = "aluminium", "dark", "walnut"
meshes = {}
origin = [0.0, 0.0, 0.0]  # x, z and turn of the group being placed


def put(x, y, z):
    ox, oz, a = origin
    return Vector((x * math.cos(a) + z * math.sin(a) + ox, -(-x * math.sin(a) + z * math.cos(a) + oz), y))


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


def box(x, y, z, w, h, d, mat, h_left=None):
    """x and z: centre. y: underside. h_left: a lower left side, for a sloping roof."""
    left = h if h_left is None else h_left
    points = [put(x + sx * w / 2, y + sy * (h if sx > 0 else left), z + sz * d / 2) for sx in (-1, 1) for sy in (0, 1) for sz in (-1, 1)]
    solid(points, BOX, mat)


def prism(outline, y, h, mat):
    """An outline seen from above, (x, z) points in order, given a height."""
    n = len(outline)
    points = [put(x, y + dy, z) for dy in (0, h) for x, z in outline]
    solid(points, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], mat)


def roll(z, y, depth, radius, mat, reach=90):
    """A padded edge running across the picture, its near side rounded over."""
    outline = [(z + radius * (1 - math.cos(a)), y - radius * (1 - math.sin(a))) for a in (i / 16 * math.pi / 2 for i in range(17))] + [(z + depth, y)]
    outline.insert(0, (z, y - 3))
    points = [put(x, py, pz) for x in (-reach, reach) for pz, py in outline]
    n = len(outline)
    solid(points, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], mat, True)


def lathe(x, z, profile, mat, sides=40):
    """A turned part: profile is (radius, height) from bottom to top."""
    points = [put(x + r * math.cos(i * math.tau / sides), y, z + r * math.sin(i * math.tau / sides)) for r, y in profile for i in range(sides)]
    faces = [(j * sides + i, j * sides + (i + 1) % sides, (j + 1) * sides + (i + 1) % sides, (j + 1) * sides + i) for j in range(len(profile) - 1) for i in range(sides)]
    solid(points, faces, mat, smooth=True)


def ball(x, y, z, r, mat):
    lathe(x, z, [(max(r * math.sin(a), 1e-4), y - r * math.cos(a)) for a in (i * math.pi / 20 for i in range(21))], mat)


def person(x, z):
    lathe(x, z, [(.001, 0), (.27, 0), (.27, .06), (.2, .12), (.27, 1.15), (.24, 1.27), (.001, 1.3)], ALU)
    ball(x, 1.55, z, .26, ALU)


def tree(x, z, s):
    lathe(x, z, [(.09 * s, 0), (.07 * s, 1.4 * s)], ALU, 16)
    ball(x, 2.1 * s, z, s, ALU)


def grove(x, z, w, d, n):
    for _ in range(n):
        tree(x + (random.random() - .5) * w, z + (random.random() - .5) * d, .75 + random.random() * .6)


def office(x, z, w, d, floors, bay, mat=ALU):
    """A recessed core behind floor plates and fins, so the light draws the facade."""
    fh = 1.7
    h = floors * fh
    box(x, 0, z, w - .7, h, d - .7, DARK)
    for i in range(floors + 1):
        box(x, i * fh - (.16 if i else 0), z, w, .32 if i else .25, d, mat)
    nx, nz = round(w / bay), round(d / bay)
    for s in (-1, 1):
        for i in range(nx + 1):
            box(x - w / 2 + .1 + i * (w - .2) / nx, 0, z + s * (d / 2 - .17), .16, h, .3, mat)
        for i in range(nz + 1):
            box(x + s * (w / 2 - .17), 0, z - d / 2 + .1 + i * (d - .2) / nz, .3, h, .16, mat)
    box(x, h, z, w, .45, d, mat)
    box(x + w * .12, h + .45, z - d * .1, w * .35, .8, d * .35, mat)


def plant(x, z, w, d, h, teeth):
    box(x, 0, z, w, h, d, ALU)
    t = w / teeth
    for i in range(teeth):
        box(x - w / 2 + t * (i + .5), h, z, t - .06, 1.9, d, ALU, h_left=.15)
    n = int(w / 1.5)
    for i in range(n):
        box(x - w / 2 + (i + .5) * w / n, h * .42, z + d / 2, w / n * .7, h * .34, .12, DARK)


def chimney(x, z, r, h):
    lathe(x, z, [(r, 0), (r * .72, h), (r * .55, h), (r * .55, h - .4), (.001, h - .4)], ALU)


def tank(x, z, r, h):
    lathe(x, z, [(r, 0), (r, h), (r * .9, h + .3), (.001, h + .45)], ALU, 64)


def truck(x, z, degrees=0, load=ALU):
    with within(x, z, degrees):
        box(0, .55, -.4, 1.5, 1.75, 5, load)
        box(0, .45, 3, 1.4, 1.35, 1.3, ALU)
        box(0, 1.1, 3.62, 1.15, .5, .1, DARK)
        for s in (-1, 1):
            for at in (3, -1.3, -2.1):
                ball(s * .6, .32, at, .34, DARK)


def warehouse(x, z, w, d, h, docks, trucks):
    box(x, 0, z, w, h, d, ALU)
    box(x, h, z, w + .3, .3, d + .3, ALU)
    r = -w / 2 + 1.5
    while r < w / 2:
        box(x + r, h + .3, z, .12, .18, d, ALU)
        r += 2.2
    for i in range(docks):
        dx = x - w / 2 + (i + .5) * w / docks
        box(dx, .5, z + d / 2, w / docks * .55, h * .55, .1, DARK)
        box(dx, h * .72, z + d / 2 + .5, w / docks * .75, .14, 1.1, ALU)
        if i in trucks:
            truck(dx, z + d / 2 + 3.6)


def walkway(x0, z0, x1, z1, y, w):
    """The covered metal link that joins the buildings."""
    dx, dz = x1 - x0, z1 - z0
    length = math.hypot(dx, dz)
    with within((x0 + x1) / 2, (z0 + z1) / 2, math.degrees(math.atan2(dx, dz))):
        box(0, y, 0, w, .22, length, ALU)
        box(0, y + 1.5, 0, w + .2, .2, length + .2, ALU)
        n = int(length / 1.1) + 1
        for s in (-1, 1):
            for i in range(n + 1):
                box(s * (w / 2 - .1), y, -length / 2 + .08 + i * (length - .16) / n, .14, 1.6, .14, ALU)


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


def front(size, power):
    """A low, wide light beside the camera, for subjects whose front is upright."""
    softbox((30 * size, 12 * size, 46 * size), (0, 2, 0), 40 * size, 14 * size, power * size * size, (1, .98, .95))


def bench(size=1, ground=0):
    """Black leather under three soft lights: how most subjects are shown. A larger subject gets the same light, scaled up."""
    roll(-90 * size, ground, 200 * size, .1, "leather", 120 * size)
    sky(.30, .05)
    for at, target, w, h, power, colour in (
        ((-16, 20, 4), (0, 1, 0), 9, 9, 2300, (1, .97, .93)),
        ((18, 9, 20), (3, 1, 0), 16, 6, 2200, (.95, .97, 1)),
        ((-8, 16, -22), (0, 2, 0), 26, 6, 1500, (.95, .97, 1)),
    ):
        softbox([v * size for v in at], [v * size for v in target], w * size, h * size, power * size * size, colour)


# One end of the walnut part, (x, z): two dovetail tails that widen toward their ends at a 1:6 slope, so the
# joint can't pull apart. The grain runs along the part, through the tails. The aluminium keeps a ledge under each
# tail, so the walnut can't drop through; screws up through the ledge, out of sight, stop it lifting out.
TAILS = [(2.4, -3), (2.4, -2.2), (4.5, -2.55), (4.5, -.35), (2.4, -.7), (2.4, .7), (4.5, .35), (4.5, 2.55), (2.4, 2.2), (2.4, 3)]
LEDGE = .8
# The same tails shaved by .02 on each flank and at the end: the clearance that lets the walnut slide in.
FITTED = [(t - .02 if t > 3 else t, z + (.02 if i in (1, 2, 5, 6) else -.02) * (0 < i < 9)) for i, (t, z) in enumerate(TAILS)]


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
    near = [(left + x, z) for x, z in TAILS] if "l" in sockets else [(left, -3), (left, 3)]
    far = [(right - x, z) for x, z in TAILS] if "r" in sockets else [(right, -3), (right, 3)]
    part(near, far, 0, h, mat)


def key(x=0, lift=0, mat="walnut-slab", h=2.42):
    """The walnut part, a tail at each end. Seated at x, or held above it."""
    part([(x - t, z) for t, z in FITTED], [(x + t, z) for t, z in FITTED], lift, h, mat)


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


def train(cars):
    """A model railway on a curved walnut board: an engine at the near end and the cars it pulls, all on one curve."""
    cx, cz, r = -36, 6, 40

    def arc(inner, outer, y, h, mat, start=-125, end=22):
        turn = [math.radians(start + i * (end - start) / 120) for i in range(121)]
        rim = [(cx + outer * math.cos(t), cz + outer * math.sin(t)) for t in turn]
        prism(rim + [(cx + inner * math.cos(t), cz + inner * math.sin(t)) for t in reversed(turn)], y, h, mat)

    def on_track(along):
        """A place on the curve, measured back from the engine; z runs forward along the track."""
        t = math.radians(12) - along / r
        return within(cx + r * math.cos(t), cz + r * math.sin(t), -math.degrees(t))

    def wheels(at):
        for z in at:
            box(0, .5, z, 1.5, .3, 1.7, DARK)
            for s in (-1, 1):
                for axle in (-.5, .5):
                    box(s * .72, .36, z + axle, .18, .64, .64, DARK)

    arc(r - 4, r + 4, -1.2, 1.2, "walnut-base")
    for s in (-1, 1):
        arc(r + s * .72 - .08, r + s * .72 + .08, .16, .2, ALU)
    for i in range(110):
        with on_track(i * .9 - 6):
            box(0, 0, 0, 2.5, .16, .36, DARK)
    with on_track(0):  # the engine: a deck, a long hood, a cab, a short nose
        wheels((-2.1, 2.1))
        box(0, 1, 0, 2, .3, 7, ALU)
        box(0, 1.3, -1.1, 1.5, 1.7, 4.4, ALU)
        box(0, 1.3, 1.95, 2, 2.2, 1.5, ALU)
        box(0, 1.3, 3, 1.4, 1, .7, ALU)
        box(0, 2.5, 2.72, 1.6, .65, .06, DARK)
        for s in (-1, 1):
            box(s * 1.01, 2.5, 1.95, .06, .65, .9, DARK)
            for i in range(6):
                box(s * .76, 1.7, -2.8 + i * .65, .06, .8, .3, DARK)
        for i in range(3):
            box(0, 3, -2.3 + i * 1.1, .8, .16, .7, DARK)
    for i in range(cars):
        with on_track(6.7 + i * 6):
            wheels((-1.75, 1.75))
            box(0, 1, 0, 1.9, .3, 5.4, ALU)
            box(0, 1.3, 0, 1.8, 1.5, 5.1, ALU)
            for s in (-1, 1):
                for j in range(7):
                    box(s * .93, 1.3, -2.4 + j * .8, .1, 1.5, .14, ALU)
            box(0, 1.05, 3, .25, .2, .8, DARK)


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
            part([(-60, -3), (-60, 3)], FITTED, 0, 2.42, "walnut-beam")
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
        half = [(x + 1.2, z) for x, z in FITTED]
        prism(half + [(-z, x) for x, z in half] + [(-x, -z) for x, z in half] + [(z, -x) for x, z in half], LEDGE, 2.5 - LEDGE, DARK)
        core = [half[0], half[-1]]
        prism(core + [(-z, x) for x, z in core] + [(-x, -z) for x, z in core] + [(z, -x) for x, z in core], 0, LEDGE, DARK)
        for turn in (0, 90, 180, 270):
            with within(0, 0, turn):
                bar(1.2, 60, "l")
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
    elif idea == "fifth":
        stacks()
        camera((0, 3, 1), 14, 24, 58, 30)
    elif idea == "portion":  # a few pieces set out from the many behind them
        for i in range(-7, 8):
            for j in range(4):
                for k in range(5 + (i * 7 + j * 5) % 4):
                    box(i * 3.1, k * 2.05, -11 - j * 3.1, 2, 2, 2, ALU)
        box(0, 0, 2, 13, .7, 8.6, "walnut-base")
        for i in range(6):
            box((i % 3 - 1) * 3.9, .7, 2 + (i // 3 - .5) * 3.9, 2, 2, 2, ALU)
        camera((0, 3, -1), 24, 24, 56, 32)
    elif idea == "train":  # one engine, and a longer train behind it
        train(12)
        camera((-1.5, .5, -3), 34, 24, 88, 27)
    else:
        raise SystemExit(f"unknown guide: {idea}")


def house(x, z, w, d, h, rise):
    """Walls, windows, and a pitched roof with its ridge along x."""
    box(x, 0, z, w, h, d, ALU)
    for i in range(int(w // 2.4)):
        box(x - w / 2 + 1.5 + i * 2.4, .9, z + d / 2, 1.3, 1.4, .06, DARK)
    a, b, eave = w / 2 + .5, d / 2 + .6, h - .1
    ends = [[put(x + s * a, eave, z - b), put(x + s * a, eave, z + b), put(x + s * a, eave + rise, z)] for s in (-1, 1)]
    solid(ends[0] + ends[1], [(0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)], ALU)


def van(x, z, degrees=0, body=ALU):
    with within(x, z, degrees):
        box(-.7, .45, 0, 4, 2, 2, body)
        box(1.85, .45, 0, 1.1, 1.15, 1.9, ALU)
        box(1.5, 1.6, 0, .5, .7, 1.7, DARK)
        for wheel in (-1.9, 1.5):
            box(wheel, 0, 0, .8, .8, 2.1, DARK)


def base(x, z, w, d):
    box(x, -1.2, z, w, 1.2, d, "walnut-base")


def business(kind):
    """One kind of business, as an architect's model: metal on a walnut base."""
    if kind == "health":
        base(0, 2.5, 34, 25)
        office(-4, -2, 11, 7, 3, 1.4)
        office(4.5, 0, 7, 9, 2, 1.4)
        box(-5, 2.1, 3.4, 4.4, .22, 4.2, ALU)
        for i in (-1, 1):
            box(-5 + i * 1.9, 0, 5.1, .16, 2.1, .16, ALU)
        walkway(3.2, 5, 1, 9.4, .1, 1.8)
        office(-1, 9.4, 5, 4, 1, 1.25)
        grove(-13, 6, 5, 8, 5)
        grove(12, 9, 4, 5, 3)
        for p in ((-6.4, 6.6), (-5, 7.4), (5, 9.4)):
            person(*p)
        camera((0, 2.2, 2.5), 32, 24, 99, 24)
    elif kind == "make":
        base(1.5, 1, 34, 24)
        plant(0, -2, 18, 11, 4, 5)
        chimney(-6, -10, .9, 8)
        chimney(-2.5, -10, .9, 7)
        tank(12, -3, 2, 4.6)
        tank(12, 2, 2, 4.6)
        walkway(-8, 7, 9, 7, .1, 1.7)
        for i in range(5):
            box(-6 + i * 3.2, .32, 7, .95, .8, .95, ALU)
        person(-3, 9.6)
        person(6, 9.6)
        camera((1, 2.6, 0), 32, 24, 107, 24)
    elif kind == "move":
        base(-1, 2.5, 34, 27)
        warehouse(0, -4, 21, 10, 4.6, 5, (0, 2, 3))
        truck(8, 9, 62)
        truck(-10.5, 11, 98)
        person(3, 4)
        person(1.6, 4.8)
        camera((0, 1.4, 2), 32, 24, 107, 24)
    elif kind == "money":
        base(1, 2, 30, 24)
        office(-3, -2, 8, 8, 6, 1.35)
        office(6, 0, 7, 7, 4, 1.35)
        office(1.5, 7.5, 9, 4, 1, 1.25)
        grove(-10, 6, 4, 7, 4)
        grove(11, 7, 4, 4, 3)
        for p in ((-4, 9), (-5, 7.6), (8, 9)):
            person(*p)
        camera((1, 3.8, 1), 32, 24, 98, 24)
    elif kind == "home":  # a house, its pool, and the crews that look after both
        base(1, 2.2, 34, 23)
        house(-3, -4, 11, 7, 3.2, 2.6)
        house(4.4, -2, 5, 6, 2.6, 1.8)
        box(4.5, 0, 7.6, 10.5, .3, 6, ALU)
        box(4.5, .3, 7.6, 9, .05, 4.5, "water")
        van(-9.5, 5.5, 68)
        van(-6, 9.5, 68)
        grove(12.5, -1, 3, 8, 5)
        for p in ((-3.4, 5.4), (-1.9, 6.4), (11.2, 8.4)):
            person(*p)
        camera((.4, 1.6, 2), 32, 26, 98, 24)
    elif kind == "group":  # companies bought one at a time, brought together
        base(0, 3.5, 34, 25)
        office(0, 0, 7, 7, 5, 1.35)
        office(-11, 1, 6, 5, 2, 1.35)
        office(10.5, -1, 5, 6, 3, 1.35)
        office(1, 11, 7, 5, 1, 1.35)
        for x0, z0, x1, z1 in ((-8, 1, -3.5, 1), (3.5, -.5, 8, -.5), (.5, 3.5, .5, 8.5)):
            walkway(x0, z0, x1, z1, .1, 2.2)
        grove(-9, 8.5, 6, 3, 4)
        for p in ((5, 6), (6.2, 7), (-4.6, 5.6)):
            person(*p)
        camera((-.2, 2.2, 2.6), 32, 30, 112, 24)
    else:
        raise SystemExit(f"unknown business: {kind}")


def smooth(a, b, v):
    t = min(1, max(0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def road(z):
    """Where the road runs at z, and how high: x and y. It winds up to a pass and goes over it."""
    far = smooth(20, -78, z)
    return 9 + 13 * math.sin(max(z, -76) / 13 + 1.1) * (1 - .55 * far) + 5 * far, 7.5 * far ** 1.4 - 9 * smooth(-78, -100, z)


def land(x, z):
    """The height of the ground: level beside the road, hills away from it."""
    rx, ry = road(z)
    away = abs(x - rx)
    hills = 5.5 + 6 * noise.noise((x / 21, z / 21, 3)) + 1.3 * noise.noise((x / 8, z / 8, 9))
    return ry + smooth(1.8, 30, away) * hills * (1 + .35 * smooth(0, -70, z))


def horizon(at, w, h):
    """Morning, far behind everything: brightest where the sky meets the land, clearing through blue to the dark."""
    m = bpy.data.materials.new("horizon")
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    nodes.clear()
    where, split, ramp = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeSeparateXYZ"), nodes.new("ShaderNodeValToRGB")
    light, end = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
    ramp.color_ramp.interpolation = "EASE"
    low, high = ramp.color_ramp.elements
    low.position, low.color = .30, (2.6, 2.45, 2.2, 1)
    high.position, high.color = .78, (.010, .014, .020, 1)
    for height, colour in ((.35, (.60, 1.0, 1.7, 1)), (.44, (.14, .42, 1.1, 1)), (.57, (.04, .13, .36, 1))):
        ramp.color_ramp.elements.new(height).color = colour
    links.new(where.outputs["Generated"], split.inputs["Vector"])
    links.new(split.outputs["Z"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], light.inputs["Color"])
    links.new(light.outputs["Emission"], end.inputs["Surface"])
    mesh = bpy.data.meshes.new("horizon")
    mesh.from_pydata([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [], [(0, 1, 2, 3)])
    mesh.materials.append(m)
    o = bpy.data.objects.new("horizon", mesh)
    o.location, o.scale = put(*at), (w / 2, 1, h / 2)
    o.visible_glossy = o.visible_diffuse = False
    scene.collection.objects.link(o)


def landscape(step=.55, cell=.4):
    """A country cut from sheets of walnut, one contour per sheet, with a metal road through it."""
    x0, x1, z0, z1 = -90, 60, -98, 24
    nx, nz = int((x1 - x0) / cell), int((z1 - z0) / cell)
    grid = [[(x0 + i * cell, z0 + j * cell, land(x0 + i * cell, z0 + j * cell)) for i in range(nx + 1)] for j in range(nz + 1)]
    sheets = {}
    for j in range(nz):
        for i in range(nx):
            a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            for tri in ((a, b, c), (a, c, d)):
                low, high = min(p[2] for p in tri), max(p[2] for p in tri)
                for n in range(math.floor(low / step), math.floor(high / step) + 1):
                    level, points, faces = n * step, *sheets.setdefault(n, ([], []))
                    top, cut = [], []
                    for p, q in zip(tri, tri[1:] + tri[:1]):
                        if p[2] >= level:
                            top.append(p[:2])
                        if (p[2] >= level) != (q[2] >= level):
                            t = (level - p[2]) / (q[2] - p[2])
                            cut.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
                            top.append(cut[-1])
                    if len(top) > 2:
                        faces.append(tuple(range(len(points), len(points) + len(top))))
                        points += [put(x, level, z) for x, z in top]
                    if len(cut) == 2:
                        faces.append(tuple(range(len(points), len(points) + 4)))
                        points += [put(x, y, z) for (x, z), y in ((cut[0], level), (cut[1], level), (cut[1], level - step), (cut[0], level - step))]
    for points, faces in sheets.values():
        solid(points, faces, "walnut-sheet")

    # The road: one ribbon of polished metal that follows every bend and ends at the crest, before its far side shows.
    points, count = [], int((z1 + 4 + 77) / .2)
    for k in range(count + 1):
        z = z1 + 4 - k * .2
        (x, y), (ahead, _), (behind, _) = road(z), road(z - .1), road(z + .1)
        size = math.hypot(ahead - behind, .2)
        across, along = .2 / size, (ahead - behind) / size
        points += [put(x + e * across, y + up, z + e * along) for e, up in ((-1.25, -.9), (-1.25, .3), (1.25, .3), (1.25, -.9))]
    solid(points, [(4 * k + e, 4 * k + e + 1, 4 * k + e + 5, 4 * k + e + 4) for k in range(count) for e in range(3)], "road")


def arches():
    """Three arches. Every stone leans on the next, and the keystone at the top locks them."""
    span, stones = 19, 9

    def stone(x, i, inner, outer, d, mat):
        a, b = (math.pi * (i + e) / stones for e in (.012, .988))
        ring = [(r * math.cos(t), r * math.sin(t)) for r, t in ((inner, a), (outer, a), (outer, b), (inner, b))]
        points = [put(x + px, 4 + py, z) for z in (-d / 2, d / 2) for px, py in ring]
        solid(points, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], mat)

    for n in (-1, 0, 1):
        for i in range(stones):
            stone(n * span, i, 6.6, 9.45, 6, "brushed")
    base(0, 0, 72, 15)
    for n in range(4):
        box((n - 1.5) * span, 0, 0, 6.2, 4, 6.4, "brushed")


def chair(x, z, degrees, mat, hide="tan"):
    with within(x, z, degrees):
        for lx in (-.95, .95):
            box(lx, 0, .95, .2, 2, .2, mat)
            box(lx, 0, -.95, .2, 4.7, .2, mat)
        box(0, 2, 0, 2.2, .24, 2.2, mat)
        box(0, 2.24, .1, 1.9, .22, 1.8, hide)
        box(0, 3.2, -.95, 1.7, 1.3, .14, mat)
        box(0, 3.3, -.84, 1.5, 1.1, .1, hide)


def table():
    """The table where the client and the firm sit down together."""
    box(0, 3.3, 0, 19, .4, 7, "walnut-base")
    for x in (-8, 8):
        for z in (-2.6, 2.6):
            box(x, 0, z, .5, 3.3, .5, "brushed")
    for x in (-6, -2, 2, 6):
        chair(x, -4.6, 0, ALU)
        chair(x, 4.6, 180, ALU)


def bridge():
    """Two parts of a business, and the one small piece that connects them."""
    for side in (-1, 1):
        box(side * 14, -3.4, 0, 20, 3.1, 15, "brushed")
        box(side * 15.2, -.3, 0, 17.6, .3, 15, "brushed")
        box(side * 5.2, -.3, -3.27, 2.4, .3, 8.46, "brushed")
        box(side * 5.2, -.3, 5.77, 2.4, .3, 3.46, "brushed")
    office(-15, -2, 9, 7, 3, 1.4)
    office(15, -2, 9, 7, 2, 1.4)
    box(0, -.3, 2.5, 12.7, .32, 3, WOOD)
    for z in (1.1, 3.9):
        box(0, 1.1, z, 12.7, .14, .14, WOOD)
        for i in range(8):
            box(-6.2 + i * 12.4 / 7, 0, z, .14, 1.1, .14, WOOD)
    for p in ((-1.6, 2.2), (.2, 2.9), (-9, 3.6), (9.4, 2.6), (10.6, 4)):
        person(*p)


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
    elif name == "joint":  # a walnut part made to fit what is already there
        bar(-60, 0, "r", h=3)
        bar(0, 60, "l", h=3)
        key(h=3.02)
        roll(-60, 0, 160, .1, "leather")
        sky(.22, .04)
        softbox((-9, 13, 3), (0, 1, 0), 7, 7, 1100, (1, .97, .93))
        softbox((9, 5, 13), (1, 1, 0), 9, 4, 700, (.95, .97, 1))
        softbox((-8, 10, -12), (0, 2, 0), 12, 5, 330, (.95, .97, 1))
        camera((.4, 1.2, .2), 30, 38, 36, 40, blur=2.2, focus=(0, 3, 2.6))
    elif name == "guide-group":  # the same model as the homepage, from the other side
        business("group")
        bench(2, -1.2)
        front(1, 26000)
        camera((0, 2.4, 3), -34, 30, 100, 26)
    elif name == "guide-train":  # a model like the ones for each kind of business, in the same light
        guide("train")
        bench(2, -1.2)
        front(1, 26000)
    elif name.startswith("guide-"):  # one idea per guide
        guide(name.removeprefix("guide-"))
        bench()
    elif name.startswith("business-"):
        business(name.removeprefix("business-"))
        bench(2, -1.2)
        front(1, 26000)
    elif name == "arches":
        arches()
        bench(2, -1.2)
        front(1, 40000)
        camera((1, 4.5, 0), 30, 24, 150, 31, blur=3, focus=(0, 8, 3))
    elif name in ("road", "road-tall"):  # the road ahead: where do you want to take your business?
        landscape()
        sky(.16, .03)
        softbox((22, 40, -150), (10, 4, -50), 110, 22, 120000, (1, .94, .86))
        softbox((-50, 60, 20), (6, 0, -30), 60, 40, 90000, (.92, .96, 1))
        horizon((0, 10, -190), 700, 90)
        if name == "road":
            camera((4, 6, -30), -5, 15, 78, 44, shift=(-.15, .055))
        else:
            camera((9, 6.4, -34), -5, 15, 78, 28)
    elif name == "table":
        table()
        bench(1.3)
        front(.7, 16000)
        camera((.4, 1.9, .4), 32, 30, 58, 28)
    elif name == "bridge":
        bridge()
        bench(2, -3.4)
        front(1, 20000)
        camera((0, 1, .5), 26, 30, 96, 28)
    elif name.startswith("blend-"):  # metal for rules, walnut for AI, and the two as one part
        kind = name.removeprefix("blend-")
        seam = {"rules": 5, "ai": -5, "both": 0}[kind]
        if kind != "ai":
            bar(seam - 11, seam + 2.4, "r")
        if kind != "rules":
            part([(seam + 2.4 - t, z) for t, z in FITTED], [(seam + 11, -3), (seam + 11, 3)], 0, 2.42, "walnut-slab")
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
    WOOD: lambda: walnut("walnut"),
    "walnut-base": lambda: walnut("walnut-base", (.08, 1, 1), .35, .06),
    "walnut-sheet": lambda: walnut("walnut-sheet", (1, .08, 1), .22, 0),
    "road": lambda: aluminium("road", (.60, .60, .61), .27, (1, 1, 1), 60, .02, 0),
    "tan": lambda: leather("tan", (.15, .062, .026)),
    "water": lambda: material("water", 0, .06, (.012, .06, .075))[0],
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
