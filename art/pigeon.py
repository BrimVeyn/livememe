# The pigeon of /nuisible, modelled and posed in code so it can be tweaked and re-rendered.
#   blender -b -P art/pigeon.py -- <out dir> [clip[:frame]] [size]
# Writes <clip>_<frame>.png; art/build.sh packs them into app/pigeon.webp.
import bpy, sys, os
from math import sin, cos, pi, radians
from mathutils import Matrix, Vector, Euler

args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]
ONLY = args[1] if len(args) > 1 else ""
SIZE = int(args[2]) if len(args) > 2 else 384
CLIPS = {"walk": 16, "idle": 24, "fly": 12, "dead": 1, "feather": 1}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def material(name, color, rough=0.55, sss=0.12):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Subsurface Weight"].default_value = sss
    b.inputs["Subsurface Radius"].default_value = (0.2, 0.15, 0.15)
    return m


SKIN = material("skin", "7C8DB8")
WING = material("wing", "8595C6")
BAR = material("bar", "2A2850")
ORANGE = material("orange", "FF5A1F")
WHITE = material("white", "FFFFFF", 0.35, 0)
NAVY = material("navy", "1E1B3C", 0.25, 0)

# Skin: slate body, darker head, mint collar where the two meet (a pigeon's iridescent neck).
nt = SKIN.node_tree
geo = nt.nodes.new("ShaderNodeNewGeometry")
sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
rng = nt.nodes.new("ShaderNodeMapRange")
rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = -0.6, 0.6
ramp = nt.nodes.new("ShaderNodeValToRGB")
stops = [(0.0, "6B7DB3"), (0.33, "6B7DB3"), (0.43, "3FC2AC"), (0.52, "35B3A2"), (0.63, "3E4982"), (1.0, "3E4982")]
while len(ramp.color_ramp.elements) < len(stops):
    ramp.color_ramp.elements.new(0.5)
for e, (p, c) in zip(ramp.color_ramp.elements, stops):
    e.position, e.color = p, srgb(c)
ramp.color_ramp.interpolation = "EASE"
nt.links.new(geo.outputs["Position"], sub.inputs[0])
nt.links.new(sub.outputs[0], dot.inputs[0])
nt.links.new(dot.outputs["Value"], rng.inputs["Value"])
nt.links.new(rng.outputs[0], ramp.inputs[0])
nt.links.new(ramp.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"])


def sphere_mesh(name):
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    return me


BALL = sphere_mesh("ball")


def M(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    if isinstance(scale, (int, float)):
        scale = (scale,) * 3
    return Matrix.LocRotScale(Vector(loc), Euler([radians(a) for a in rot]), Vector(scale))


made = []


def ball(mat, matrix):
    me = BALL.copy()
    me.materials.append(mat)
    o = bpy.data.objects.new("part", me)
    o.matrix_world = matrix
    scene.collection.objects.link(o)
    made.append(o)
    return o


def tube(mat, points, radius):
    cu = bpy.data.curves.new("tube", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = radius, 8, True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points):
        p.co = (*co, 1)
    sp.use_endpoint_u, sp.order_u, sp.resolution_u = True, 3, 12
    cu.materials.append(mat)
    o = bpy.data.objects.new("tube", cu)
    scene.collection.objects.link(o)
    made.append(o)
    for p in (points[0], points[-1]):
        ball(mat, M(p, scale=radius))


def blob(mat, matrices, voxel=0.028, smooth=14):
    """Spheres fused into one soft clay volume."""
    verts, faces = [], []
    for mx in matrices:
        n = len(verts)
        verts += [mx @ v.co for v in BALL.vertices]
        faces += [[i + n for i in p.vertices] for p in BALL.polygons]
    me = bpy.data.meshes.new("blob")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    o = bpy.data.objects.new("blob", me)
    scene.collection.objects.link(o)
    r = o.modifiers.new("r", "REMESH"); r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", voxel, True
    s = o.modifiers.new("s", "SMOOTH"); s.factor, s.iterations = 0.5, smooth
    made.append(o)
    return o


def build(clip, k):
    """One pose. The bird faces +X; k goes 0..1 over the clip."""
    if clip == "feather":
        c = M((-0.08, 0, 1.28), (0, -35, 0))
        blob(WING, [c @ M(scale=(0.95, 0.10, 0.34)), c @ M((0.35, 0, 0.05), scale=(0.75, 0.08, 0.22))], 0.022, 12)
        tube(WHITE, [c @ Vector((-1.25, -0.1, -0.04)), c @ Vector((0, -0.13, 0)), c @ Vector((0.8, -0.09, 0.04))], 0.035)
        return
    a = 2 * pi * k
    bob = roll = pitch = 0.0
    head = Vector((0, 0, 0)); head_rot = [0, 0, 0]
    feet = [(0.0, 0.0, 0.0), (0.0, 0.0, 0.0)]  # x, lift, toe pitch
    flap = None; lid = 0.32; pupil = Vector((0.0, 0.0)); squint = 1.0; dead = False; tucked = False

    if clip == "walk":
        bob = 0.045 * abs(sin(a)); roll = 5 * sin(a)
        # Pigeon walk: the head stays put, then snaps forward, twice per cycle.
        t = (2 * k) % 1
        head.x = 0.16 * ((1 - t / 0.7) * 2 - 1 if t < 0.7 else ((t - 0.7) / 0.3) * 2 - 1)
        head.z = -0.02 * cos(2 * a)
        for i, ph in enumerate((0, pi)):
            s = a + ph
            feet[i] = (-0.27 * cos(s), 0.2 * max(0, sin(s)), 28 * max(0, sin(s)))
    elif clip == "idle":
        bob = 0.012 * sin(a)
        # Stares at you, tilts its head, blinks.
        e = min(1, max(0, min((k - 0.2) / 0.1, (0.85 - k) / 0.1)))
        e = e * e * (3 - 2 * e)
        head_rot = [16 * e, 0, -30 * e]
        pupil = Vector((-0.3 * e, 0.0))
        lid = 1.0 if 0.5 < k < 0.57 else 0.32
    elif clip == "fly":
        pitch = -16; bob = 0.35 - 0.09 * sin(a); flap = 58 * sin(a) + 12
        lid = 0.0; tucked = True; squint = 0.8
    elif clip == "dead":
        dead = True; lid = 0.0; flap = 62; tucked = True

    root = M((0, 0, bob), (roll, pitch, 0))
    H = root @ M(Vector((0.44, 0, 1.92)) + head, head_rot)  # head frame

    # Body, neck, head, tail and tuft: one volume, like the mascot.
    parts = [
        root @ M((-0.08, 0, 0.98), (0, 12, 0), (0.86, 0.72, 0.70)),
        root @ M((0.24, 0, 1.12), (0, 0, 0), (0.60, 0.62, 0.62)),
        root @ M(Vector((0.36, 0, 1.52)) + head * 0.5, (0, 0, 0), (0.45, 0.46, 0.50)),
        H @ M((0, 0, 0), (0, 0, 0), (0.59, 0.58, 0.56)),
        H @ M((-0.14, 0.06, 0.56), (0, -24, 0), (0.085, 0.085, 0.25)),
        H @ M((-0.33, -0.05, 0.42), (0, -62, 0), (0.08, 0.08, 0.22)),
    ]
    for y, r in ((-0.17, 9), (0, 0), (0.17, -9)):
        parts.append(root @ M((-0.98, y, 0.88), (0, -10, r), (0.52, 0.15, 0.085)))
    blob(SKIN, parts)
    axis = (H.translation - (root @ Vector((0.05, 0, 1.0)))).normalized()
    sub.inputs[1].default_value = root @ (Vector((0.33, 0, 1.52)) + head * 0.5)
    dot.inputs[1].default_value = axis

    # Eyes: big tilted ovals, navy pupils, half-closed lids.
    for side in (-1, 1):
        E = H @ M((0.35, side * 0.262, 0.10), (0, 0, side * 36)) @ M(rot=(side * -8, -6, 0))
        ball(WHITE, E @ M(scale=(0.17, 0.27, 0.335 * squint)))
        if dead:
            for r in (45, -45):
                ball(NAVY, E @ M((0.162, 0, 0), (r, 0, 0), (0.03, 0.042, 0.19)))
        else:
            px = pupil.x if side < 0 else -pupil.x * 0.2
            ball(NAVY, E @ M((0.095, side * -0.075 + px * 0.2, -0.04 + pupil.y), scale=(0.092, 0.135, 0.185 * squint)))
            ball(WHITE, E @ M((0.176, side * -0.10 + px * 0.2, 0.05), scale=(0.018, 0.032, 0.04)))
        if lid > 0:
            # A slightly larger shell, cut by a plane: the closed part of the eyelid.
            o = ball(LID, E @ M(scale=(0.188, 0.285, 0.35 * squint)))
            cut = 1 - 2 * lid
            import bmesh
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, cut),
                                   plane_no=(0, side * 0.24, -1), clear_outer=True)
            bm.to_mesh(o.data); bm.free()
            sol = o.modifiers.new("t", "SOLIDIFY"); sol.thickness = 0.06; sol.offset = 1

    # Beak with its white cere.
    blob(ORANGE, [H @ M((0.63, 0, -0.14), (0, 14, 0), (0.18, 0.125, 0.105)),
                  H @ M((0.77, 0, -0.20), (0, 32, 0), (0.12, 0.075, 0.07))], 0.012, 8)
    for side in (-1, 1):
        ball(WHITE, H @ M((0.62, side * 0.052, -0.035), (0, 20, 0), (0.08, 0.06, 0.055)))

    # Wings: folded on the sides or flapping around the shoulder.
    for side in (-1, 1):
        if flap is None:
            W = root @ M((-0.18, side * 0.62, 1.06), (side * -8, 10, side * 7))
            blob(WING, [W @ M((0.05, 0, 0.02), scale=(0.52, 0.15, 0.37)),
                        W @ M((-0.38, 0, -0.06), (0, 6, 0), (0.42, 0.10, 0.20))], 0.022, 10)
            for x, h in ((-0.12, 0.235), (-0.36, 0.17)):
                ball(BAR, W @ M((x, side * (0.115 if x > -0.2 else 0.082), -0.04), (0, 14, 0), (0.062, 0.05, h)))
        else:
            W = root @ M((-0.24, side * 0.52, 1.30), (side * flap, 0, 0))
            blob(WING, [W @ M((0, side * 0.40, 0), (0, 0, side * 6), (0.40, 0.62, 0.11)),
                        W @ M((-0.06, side * 0.70, 0), (0, 0, side * 12), (0.34, 0.60, 0.09)),
                        W @ M((-0.26, side * 0.66, 0), (0, 0, side * 26), (0.20, 0.56, 0.075))], 0.022, 18)

    # Legs and three-toed feet.
    for i, side in enumerate((-1, 1)):
        x, lift, toe = feet[i]
        hip = root @ Vector((0.02, side * 0.27, 0.50))
        if tucked:
            if dead:
                foot = root @ Vector((0.18 + 0.08 * side, side * 0.32, -0.12)); T = M(foot, (0, 50, 0))
            else:
                foot = root @ Vector((-0.42, side * 0.25, 0.10)); T = M(foot, (0, 75, 0))
        else:
            foot = Vector((0.08 + x, side * 0.27, 0.07 + lift)); T = M(foot, (0, toe, 0))
        knee = (hip + foot) / 2 + Vector((-0.06, 0, 0))
        tube(ORANGE, [hip, knee, foot], 0.062)
        for r in (-34, 0, 34):
            tip = T @ M(rot=(0, 0, r)) @ Vector((0.27, 0, 0))
            tube(ORANGE, [foot, (foot + tip) / 2, tip], 0.055)
        tube(ORANGE, [foot, foot, T @ Vector((-0.14, 0, 0))], 0.05)


LID = material("lid", "4A5692")


def light(kind, loc, energy, size, color):
    d = bpy.data.lights.new("l", kind); d.energy, d.color = energy, color
    d.size = size
    o = bpy.data.objects.new("l", d); o.location = loc
    o.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)


# Soft key from the upper left, mint bounce behind: the icon's light.
light("AREA", (-1.5, -5.5, 6), 430, 3.5, (1, 0.97, 0.94))
light("AREA", (6, -4, 2.5), 170, 5, (0.9, 0.95, 1))
light("AREA", (-3, 5, 4), 260, 3, (0.55, 1, 0.9))
world = bpy.data.worlds.new("w"); scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.82, 1, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.42

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"; cam.data.ortho_scale = 3.65
target = Vector((-0.08, 0, 1.28))
cam.location = target + Vector((5.2, -8.5, 1.9))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(cam); scene.camera = cam

scene.render.engine = "CYCLES"
scene.cycles.samples = 64
scene.cycles.use_denoising = True
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "METAL"; pr.get_devices()
    for d in pr.devices: d.use = True
    scene.cycles.device = "GPU"
except Exception as e:
    print("CPU render:", e)
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "Standard"

for clip, n in CLIPS.items():
    name, _, frame = ONLY.partition(":")
    if name and name != clip:
        continue
    for f in range(n):
        if frame and int(frame) != f:
            continue
        for o in made:
            bpy.data.objects.remove(o)
        made.clear()
        build(clip, f / n)
        scene.render.filepath = os.path.join(OUT, f"{clip}_{f:02d}.png")
        bpy.ops.render.render(write_still=True)
